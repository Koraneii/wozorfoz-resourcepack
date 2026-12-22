package fr.wozorfoz.scene;

import com.sk89q.worldedit.EditSession;
import com.sk89q.worldedit.WorldEdit;
import com.sk89q.worldedit.WorldEditException;
import com.sk89q.worldedit.bukkit.BukkitAdapter;
import com.sk89q.worldedit.extent.clipboard.BlockArrayClipboard;
import com.sk89q.worldedit.function.operation.ForwardExtentCopy;
import com.sk89q.worldedit.function.operation.Operations;
import com.sk89q.worldedit.math.BlockVector3;
import com.sk89q.worldedit.math.Vector3;
import com.sk89q.worldedit.math.transform.AffineTransform;
import com.sk89q.worldedit.regions.CuboidRegion;
import com.sk89q.worldedit.regions.Region;
import com.sk89q.worldedit.session.ClipboardHolder;
import com.sk89q.worldedit.world.block.BlockTypes;
import io.papermc.paper.entity.TeleportFlag;
import org.bukkit.Art;
import org.bukkit.Bukkit;
import org.bukkit.Chunk;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.Particle;
import org.bukkit.Rotation;
import org.bukkit.World;
import org.bukkit.block.BlockFace;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabExecutor;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Entity;
import org.bukkit.entity.GlowItemFrame;
import org.bukkit.entity.Hanging;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.ItemFrame;
import org.bukkit.entity.Painting;
import org.bukkit.entity.Player;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.BoundingBox;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.logging.Level;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * WzScene : déplace la scène du concert d'un seul coup. Les blocs passent par WorldEdit (avec rotation),
 * les entités sont téléportées (elles gardent leur UUID, auquel les plugins se réfèrent), et chaque
 * plugin de l'Empire recale ses propres réglages via « <commande> scene-preparer / scene-deplacer ».
 */
public final class ScenePlugin extends JavaPlugin implements TabExecutor {

    /** Plugins pilotés : nom du plugin, commande. */
    private static final String[][] PLUGINS = {
            {"WzLumieres", "lumiere"}, {"WzEclairage", "eclairage"}, {"WzPyro", "pyro"}, {"WzEcrans", "ecran"},
            {"WzCamera", "camera"}, {"WzPublic", "public"}, {"WzLasers", "laser"}, {"WzRegie", "regie"},
            {"pv-addon-enceintes", "enceinte"}};

    private File fichier;
    // ancre : bloc de référence et regard (multiple de 90°), région de la scène
    private String monde;
    private int ax, ay, az, x1, y1, z1, x2, y2, z2;
    private float lacet;
    private boolean ancree;

    /** Déplacement en attente de confirmation. */
    private Mouvement attente;
    private long attenteFin;
    /** Dernier déplacement fait (pour /scene annuler). */
    private Mouvement dernier;
    private BlockArrayClipboard avantDestination;
    private boolean enCours;

    /** Déplacement : rotation par quarts de tour autour du centre du bloc d'ancre, puis translation. */
    record Mouvement(String monde, int ax, int ay, int az, int dx, int dy, int dz, int quarts,
                     int x1, int y1, int z1, int x2, int y2, int z2, boolean garderAir) {

        double[] point(double x, double y, double z) {
            double ox = ax + 0.5, oz = az + 0.5, rx = x - ox, rz = z - oz;
            for (int k = 0; k < quarts; k++) {
                double t = rx;
                rx = -rz;
                rz = t;
            }
            return new double[]{ox + rx + dx, y + dy, oz + rz + dz};
        }

        int[] bloc(int x, int y, int z) {
            double[] p = point(x + 0.5, y + 0.5, z + 0.5);
            return new int[]{(int) Math.floor(p[0]), (int) Math.floor(p[1]), (int) Math.floor(p[2])};
        }

        /** Boîte de la scène une fois déplacée. */
        int[] destination() {
            int[] a = bloc(x1, y1, z1), b = bloc(x2, y2, z2);
            return new int[]{Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.min(a[2], b[2]),
                    Math.max(a[0], b[0]), Math.max(a[1], b[1]), Math.max(a[2], b[2])};
        }

        /** Le mouvement inverse, qui ramène la scène à sa place. */
        Mouvement inverse() {
            int[] d = destination();
            return new Mouvement(monde, ax + dx, ay + dy, az + dz, -dx, -dy, -dz, Math.floorMod(-quarts, 4),
                    d[0], d[1], d[2], d[3], d[4], d[5], garderAir);
        }

        /** Arguments transmis aux plugins : monde ox oy oz dx dy dz quarts x1 y1 z1 x2 y2 z2. */
        String arguments() {
            return monde + " " + (ax + 0.5) + " " + ay + " " + (az + 0.5) + " " + dx + " " + dy + " " + dz + " " + quarts
                    + " " + x1 + " " + y1 + " " + z1 + " " + x2 + " " + y2 + " " + z2;
        }

        boolean dans(Location l) {
            return l.getWorld() != null && l.getWorld().getName().equals(monde)
                    && l.getX() >= x1 && l.getX() < x2 + 1 && l.getY() >= y1 && l.getY() < y2 + 1
                    && l.getZ() >= z1 && l.getZ() < z2 + 1;
        }

        float lacet(float yaw) {
            float r = yaw + 90f * quarts;
            while (r > 180f) r -= 360f;
            while (r <= -180f) r += 360f;
            return r;
        }

        BlockFace face(BlockFace f) {
            BlockFace r = f;
            for (int k = 0; k < quarts; k++) {
                r = switch (r) {
                    case NORTH -> BlockFace.EAST;
                    case EAST -> BlockFace.SOUTH;
                    case SOUTH -> BlockFace.WEST;
                    case WEST -> BlockFace.NORTH;
                    default -> r;
                };
            }
            return r;
        }
    }

    @Override
    public void onEnable() {
        getDataFolder().mkdirs();
        fichier = new File(getDataFolder(), "ancre.yml");
        charger();
        var c = getCommand("scene");
        if (c != null) {
            c.setExecutor(this);
            c.setTabCompleter(this);
        }
    }

    // ---------------------------------------------------------------- ancre

    private void charger() {
        if (!fichier.exists()) return;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(fichier);
        monde = y.getString("monde");
        ax = y.getInt("ancre.x"); ay = y.getInt("ancre.y"); az = y.getInt("ancre.z");
        lacet = (float) y.getDouble("ancre.lacet");
        x1 = y.getInt("region.x1"); y1 = y.getInt("region.y1"); z1 = y.getInt("region.z1");
        x2 = y.getInt("region.x2"); y2 = y.getInt("region.y2"); z2 = y.getInt("region.z2");
        ancree = monde != null;
    }

    private void sauver() {
        YamlConfiguration y = new YamlConfiguration();
        y.set("monde", monde);
        y.set("ancre.x", ax); y.set("ancre.y", ay); y.set("ancre.z", az);
        y.set("ancre.lacet", lacet);
        y.set("region.x1", x1); y.set("region.y1", y1); y.set("region.z1", z1);
        y.set("region.x2", x2); y.set("region.y2", y2); y.set("region.z2", z2);
        try {
            y.save(fichier);
        } catch (IOException e) {
            getLogger().log(Level.WARNING, "Sauvegarde de ancre.yml impossible", e);
        }
    }

    private static float regard(float yaw) {
        return Math.round(yaw / 90f) * 90f;
    }

    private void ancrer(Player p) {
        Region r;
        try {
            r = WorldEdit.getInstance().getSessionManager().get(BukkitAdapter.adapt(p))
                    .getSelection(BukkitAdapter.adapt(p.getWorld()));
        } catch (Exception e) {
            p.sendMessage("§cSélectionne d'abord toute la scène avec WorldEdit (//wand, //pos1, //pos2), fosse et décors compris.");
            return;
        }
        BlockVector3 mn = r.getMinimumPoint(), mx = r.getMaximumPoint();
        monde = p.getWorld().getName();
        x1 = mn.x(); y1 = mn.y(); z1 = mn.z();
        x2 = mx.x(); y2 = mx.y(); z2 = mx.z();
        Location l = p.getLocation();
        ax = l.getBlockX(); ay = l.getBlockY(); az = l.getBlockZ();
        lacet = regard(l.getYaw());
        ancree = true;
        sauver();
        dernier = null;
        p.sendMessage("§aAncre posée ici, regard " + nomRegard(lacet) + ". Scène : " + (x2 - x1 + 1) + " × " + (y2 - y1 + 1)
                + " × " + (z2 - z1 + 1) + " blocs.");
        p.sendMessage("§7Va au nouvel emplacement, place-toi comme ici et regarde dans la même direction relative, puis §e/scene apercu§7.");
    }

    private static String nomRegard(float yaw) {
        return switch (Math.floorMod(Math.round(yaw / 90f), 4)) {
            case 0 -> "sud";
            case 1 -> "ouest";
            case 2 -> "nord";
            default -> "est";
        };
    }

    /** Mouvement qui amène l'ancre à la position du joueur ; rotation : imposée, ou d'après son regard. */
    private Mouvement mouvementVers(Player p, Integer rotationForcee, boolean garderAir) {
        Location l = p.getLocation();
        if (!l.getWorld().getName().equals(monde)) {
            p.sendMessage("§cLe déplacement doit se faire dans le même monde que l'ancre (" + monde + ").");
            return null;
        }
        int quarts = rotationForcee != null ? Math.floorMod(rotationForcee / 90, 4)
                : Math.floorMod(Math.round((regard(l.getYaw()) - lacet) / 90f), 4);
        return new Mouvement(monde, ax, ay, az, l.getBlockX() - ax, l.getBlockY() - ay, l.getBlockZ() - az, quarts,
                x1, y1, z1, x2, y2, z2, garderAir);
    }

    // ---------------------------------------------------------------- aperçu

    private void apercu(Player p, Mouvement m) {
        int[] d = m.destination();
        World w = p.getWorld();
        int blocs = 0;
        for (int x = d[0]; x <= d[3]; x++)
            for (int y = d[1]; y <= d[4]; y++)
                for (int z = d[2]; z <= d[5]; z++) {
                    if (x >= m.x1() && x <= m.x2() && y >= m.y1() && y <= m.y2() && z >= m.z1() && z <= m.z2()) continue;
                    if (!w.getBlockAt(x, y, z).getType().isAir()) blocs++;
                }
        int entites = entitesDe(m, w).size();
        p.sendMessage("§6Aperçu : §edécalage " + m.dx() + " " + m.dy() + " " + m.dz() + ", rotation " + (m.quarts() * 90) + "°§6.");
        p.sendMessage("§7" + entites + " entité(s) à déplacer. " + (blocs == 0 ? "§aEmplacement libre."
                : "§c" + blocs + " bloc(s) existants seront remplacés à l'arrivée §7(ajoute « sans-air » pour garder ceux qui tombent dans les vides de la scène)."));
        p.sendMessage("§7Le contour orange montre où la scène atterrira (15 s). §e/scene deplacer §7pour lancer.");
        int[] t = {0};
        Bukkit.getScheduler().runTaskTimer(this, task -> {
            if (t[0]++ >= 30 || !p.isOnline()) {
                task.cancel();
                return;
            }
            contour(p, d);
        }, 0L, 10L);
    }

    private void contour(Player p, int[] d) {
        Particle.DustOptions c = new Particle.DustOptions(Color.ORANGE, 1.5f);
        double xa = d[0], ya = d[1], za = d[2], xb = d[3] + 1, yb = d[4] + 1, zb = d[5] + 1;
        double[][] aretes = {
                {xa, ya, za, xb, ya, za}, {xa, ya, zb, xb, ya, zb}, {xa, yb, za, xb, yb, za}, {xa, yb, zb, xb, yb, zb},
                {xa, ya, za, xa, ya, zb}, {xb, ya, za, xb, ya, zb}, {xa, yb, za, xa, yb, zb}, {xb, yb, za, xb, yb, zb},
                {xa, ya, za, xa, yb, za}, {xb, ya, za, xb, yb, za}, {xa, ya, zb, xa, yb, zb}, {xb, ya, zb, xb, yb, zb}};
        for (double[] a : aretes) {
            double len = Math.max(Math.abs(a[3] - a[0]), Math.max(Math.abs(a[4] - a[1]), Math.abs(a[5] - a[2])));
            int n = (int) Math.max(1, len);
            for (int i = 0; i <= n; i++) {
                double f = i / (double) n;
                p.spawnParticle(Particle.DUST, a[0] + (a[3] - a[0]) * f, a[1] + (a[4] - a[1]) * f, a[2] + (a[5] - a[2]) * f,
                        1, 0, 0, 0, 0, c);
            }
        }
    }

    // ---------------------------------------------------------------- déplacement

    private List<Entity> entitesDe(Mouvement m, World w) {
        BoundingBox b = new BoundingBox(m.x1(), m.y1(), m.z1(), m.x2() + 1, m.y2() + 1, m.z2() + 1);
        List<Entity> l = new ArrayList<>();
        for (Entity e : w.getNearbyEntities(b)) {
            if (e instanceof Player || e.getVehicle() != null) continue;
            l.add(e);
        }
        return l;
    }

    private Set<long[]> tronçons(Mouvement m) {
        Set<long[]> s = new HashSet<>();
        int[] d = m.destination();
        for (int[] r : new int[][]{{m.x1(), m.z1(), m.x2(), m.z2()}, {d[0], d[2], d[3], d[5]}})
            for (int cx = r[0] >> 4; cx <= r[2] >> 4; cx++)
                for (int cz = r[1] >> 4; cz <= r[3] >> 4; cz++) s.add(new long[]{cx, cz});
        return s;
    }

    /** Charge les tronçons de départ et d'arrivée, laisse 2 s aux entités pour charger, puis déplace. */
    private void lancer(CommandSender s, Mouvement m, boolean annulation) {
        World w = Bukkit.getWorld(m.monde());
        if (w == null) {
            s.sendMessage("§cMonde « " + m.monde() + " » introuvable.");
            return;
        }
        enCours = true;
        Set<long[]> chunks = tronçons(m);
        for (long[] c : chunks) w.addPluginChunkTicket((int) c[0], (int) c[1], this);
        s.sendMessage("§7Chargement de " + chunks.size() + " tronçon(s)…");
        Bukkit.getScheduler().runTaskLater(this, () -> {
            try {
                executer(s, m, w, annulation);
            } catch (Exception ex) {
                getLogger().log(Level.SEVERE, "Déplacement de la scène interrompu", ex);
                s.sendMessage("§cDéplacement interrompu : " + ex.getMessage() + " §7(sauvegardes dans plugins/WzScene/sauvegardes)");
            } finally {
                enCours = false;
                Bukkit.getScheduler().runTaskLater(this, () -> {
                    for (long[] c : chunks) w.removePluginChunkTicket((int) c[0], (int) c[1], this);
                }, 100L);
            }
        }, 40L);
    }

    private void executer(CommandSender s, Mouvement m, World w, boolean annulation) throws WorldEditException {
        File dossier = sauvegarder();
        CommandSender console = Bukkit.getConsoleSender();
        String args = m.arguments();

        // 1. chaque plugin éteint et retire ce qui ne doit pas être copié (lumière, cadres, sons)
        for (String[] pl : PLUGINS)
            if (Bukkit.getPluginManager().isPluginEnabled(pl[0])) Bukkit.dispatchCommand(console, pl[1] + " scene-preparer " + args);

        // 2. entités à emporter (après la préparation : les cadres des écrans sont déjà retirés)
        List<Entity> entites = entitesDe(m, w);

        // 3. blocs : copie de la scène, photo de l'arrivée (pour /scene annuler), vidage, collage tourné
        com.sk89q.worldedit.world.World we = BukkitAdapter.adapt(w);
        CuboidRegion source = new CuboidRegion(we, BlockVector3.at(m.x1(), m.y1(), m.z1()), BlockVector3.at(m.x2(), m.y2(), m.z2()));
        int[] d = m.destination();
        CuboidRegion arrivee = new CuboidRegion(we, BlockVector3.at(d[0], d[1], d[2]), BlockVector3.at(d[3], d[4], d[5]));
        BlockArrayClipboard scene = new BlockArrayClipboard(source);
        scene.setOrigin(BlockVector3.at(m.ax(), m.ay(), m.az()));
        BlockArrayClipboard photo = new BlockArrayClipboard(arrivee);
        photo.setOrigin(arrivee.getMinimumPoint());
        try (EditSession es = WorldEdit.getInstance().newEditSessionBuilder().world(we).maxBlocks(-1).build()) {
            copier(es, source, scene);
            if (!annulation) copier(es, arrivee, photo);
            es.setBlocks((Region) source, BlockTypes.AIR.getDefaultState());
            ClipboardHolder h = new ClipboardHolder(scene);
            h.setTransform(rotation(m.quarts()));
            Operations.complete(h.createPaste(es).to(BlockVector3.at(m.ax() + m.dx(), m.ay() + m.dy(), m.az() + m.dz()))
                    .ignoreAirBlocks(m.garderAir()).copyEntities(false).build());
        }

        // 4. entités : téléportées (même UUID), les cadres et tableaux sont recréés
        int tp = 0, recrees = 0;
        for (Entity e : entites) {
            if (!e.isValid()) continue;
            if (e instanceof Hanging hg) {
                if (recreer(hg, m)) recrees++;
                continue;
            }
            Location l = e.getLocation();
            double[] p = m.point(l.getX(), l.getY(), l.getZ());
            Location n = new Location(w, p[0], p[1], p[2], m.lacet(l.getYaw()), l.getPitch());
            if (e.teleport(n, TeleportFlag.EntityState.RETAIN_PASSENGERS)) tp++;
        }

        // 5. chaque plugin recale ses réglages et rallume
        for (String[] pl : PLUGINS)
            if (Bukkit.getPluginManager().isPluginEnabled(pl[0])) Bukkit.dispatchCommand(console, pl[1] + " scene-deplacer " + args);

        // 6. la nouvelle ancre devient la référence
        Mouvement fait = m;
        ax = m.ax() + m.dx(); ay = m.ay() + m.dy(); az = m.az() + m.dz();
        lacet = m.lacet(lacet);
        x1 = d[0]; y1 = d[1]; z1 = d[2]; x2 = d[3]; y2 = d[4]; z2 = d[5];
        sauver();

        if (annulation) {
            // remettre ce qui se trouvait à l'emplacement d'arrivée avant le premier déplacement
            if (avantDestination != null) {
                try (EditSession es = WorldEdit.getInstance().newEditSessionBuilder().world(we).maxBlocks(-1).build()) {
                    ClipboardHolder h = new ClipboardHolder(avantDestination);
                    Operations.complete(h.createPaste(es).to(avantDestination.getOrigin()).ignoreAirBlocks(true).copyEntities(false).build());
                }
            }
            dernier = null;
            avantDestination = null;
            s.sendMessage("§aScène remise à sa place d'origine.");
        } else {
            dernier = fait;
            avantDestination = photo;
            s.sendMessage("§aScène déplacée : §f" + tp + "§a entité(s) téléportée(s), §f" + recrees
                    + "§a cadre(s) recréé(s). Réglages sauvegardés dans §f" + dossier.getName() + "§a.");
            s.sendMessage("§7Rallume la scène (ambiance, lumières) et vérifie un projecteur et un écran. §e/scene annuler §7pour revenir en arrière.");
        }
    }

    private static void copier(EditSession es, CuboidRegion r, BlockArrayClipboard c) throws WorldEditException {
        ForwardExtentCopy copie = new ForwardExtentCopy(es, r, c, r.getMinimumPoint());
        copie.setCopyingEntities(false);
        copie.setCopyingBiomes(false);
        Operations.complete(copie);
    }

    /** Rotation WorldEdit équivalente à nos quarts de tour ((x, z) -> (-z, x)), quel que soit le sens de WorldEdit. */
    private static AffineTransform rotation(int quarts) {
        if (quarts == 0) return new AffineTransform();
        Vector3 v = new AffineTransform().rotateY(90).apply(Vector3.at(1, 0, 0));
        double sens = v.z() > 0 ? 1 : -1;
        return new AffineTransform().rotateY(sens * 90 * quarts);
    }

    /** Les cadres et tableaux ne se téléportent pas : on les recrée au même endroit relatif. */
    private boolean recreer(Hanging hg, Mouvement m) {
        Location l = hg.getLocation();
        int[] b = m.bloc(l.getBlockX(), l.getBlockY(), l.getBlockZ());
        BlockFace face = m.face(hg.getFacing());
        World w = l.getWorld();
        Location n = new Location(w, b[0] + 0.5, b[1] + 0.5, b[2] + 0.5);
        try {
            if (hg instanceof ItemFrame f) {
                ItemStack item = f.getItem();
                Rotation rot = f.getRotation();
                boolean visible = f.isVisible(), fixe = f.isFixed();
                Class<? extends ItemFrame> type = f instanceof GlowItemFrame ? GlowItemFrame.class : ItemFrame.class;
                f.remove();
                w.spawn(n, type, x -> {
                    x.setFacingDirection(face, true);
                    x.setItem(item, false);
                    x.setRotation(rot);
                    x.setVisible(visible);
                    x.setFixed(fixe);
                });
                return true;
            }
            if (hg instanceof Painting pt) {
                Art art = pt.getArt();
                pt.remove();
                w.spawn(n, Painting.class, x -> {
                    x.setFacingDirection(face, true);
                    x.setArt(art, true);
                });
                return true;
            }
        } catch (IllegalArgumentException ex) {
            getLogger().warning("Cadre non recréé en " + b[0] + " " + b[1] + " " + b[2] + " : " + ex.getMessage());
        }
        return false;
    }

    /** Copie les réglages de tous les plugins avant de toucher à quoi que ce soit. */
    private File sauvegarder() {
        File dossier = new File(getDataFolder(), "sauvegardes/" + new SimpleDateFormat("yyyy-MM-dd_HH-mm-ss").format(new Date()));
        File plugins = getDataFolder().getParentFile();
        for (String[] pl : PLUGINS) {
            File src = new File(plugins, pl[0]);
            File[] yml = src.listFiles((dir, n) -> n.endsWith(".yml"));
            if (yml == null) continue;
            File dst = new File(dossier, pl[0]);
            dst.mkdirs();
            for (File f : yml) {
                try {
                    Files.copy(f.toPath(), new File(dst, f.getName()).toPath(), StandardCopyOption.REPLACE_EXISTING);
                } catch (IOException e) {
                    getLogger().warning("Sauvegarde de " + f + " impossible : " + e.getMessage());
                }
            }
        }
        return dossier;
    }

    // ---------------------------------------------------------------- doublons

    private static final Pattern UUID_TEXTE =
            Pattern.compile("[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}");

    /** Entités auxquelles les réglages des plugins font référence (têtes et socles de lyre, optiques…). */
    private Set<UUID> references() throws IOException {
        Set<UUID> s = new HashSet<>();
        for (String[] pl : PLUGINS) {
            File[] yml = new File(getDataFolder().getParentFile(), pl[0]).listFiles((dir, n) -> n.endsWith(".yml"));
            if (yml == null) continue;
            for (File f : yml) {
                Matcher m = UUID_TEXTE.matcher(Files.readString(f.toPath()));
                while (m.find()) s.add(UUID.fromString(m.group()));
            }
        }
        return s;
    }

    /**
     * Matériel de scène posé deux fois au même endroit (ancien défaut de pose sur tapis) : garde l'exemplaire
     * connu des plugins, ou à défaut le premier. Ne regarde que les tronçons chargés.
     */
    private void doublons(CommandSender s, boolean retirer) {
        Set<UUID> connus;
        try {
            connus = references();
        } catch (IOException e) {
            s.sendMessage("§cRéglages des plugins illisibles, rien n'a été touché : " + e.getMessage());
            return;
        }
        Map<String, List<Entity>> groupes = new HashMap<>();
        for (World w : Bukkit.getWorlds()) {
            for (ItemDisplay e : w.getEntitiesByClass(ItemDisplay.class)) {
                if (!e.getScoreboardTags().contains("wz_sc_obj")) continue;
                ItemStack it = e.getItemStack();
                if (it == null || !it.hasItemMeta() || !it.getItemMeta().hasItemModel()) continue;
                Location l = e.getLocation();
                String cle = w.getName() + " " + it.getItemMeta().getItemModel() + " " + Math.round(l.getX() * 16) + " "
                        + Math.round(l.getY() * 16) + " " + Math.round(l.getZ() * 16);
                groupes.computeIfAbsent(cle, k -> new ArrayList<>()).add(e);
            }
        }
        int trop = 0;
        for (List<Entity> g : groupes.values()) {
            if (g.size() < 2) continue;
            boolean connu = g.stream().anyMatch(e -> connus.contains(e.getUniqueId()));
            for (int i = 0; i < g.size(); i++) {
                Entity e = g.get(i);
                if (connu ? connus.contains(e.getUniqueId()) : i == 0) continue;
                trop++;
                if (retirer) e.remove();
            }
        }
        if (trop == 0) s.sendMessage("§aAucun matériel en double dans les tronçons chargés.");
        else if (retirer) s.sendMessage("§a" + trop + " élément(s) en double retiré(s). Les projecteurs enregistrés sont gardés.");
        else s.sendMessage("§e" + trop + " élément(s) en double. §7Pour les enlever : §e/scene doublons retirer");
    }

    // ---------------------------------------------------------------- commandes

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        String sous = a.length == 0 ? "aide" : a[0].toLowerCase(Locale.ROOT);
        if (enCours && !sous.equals("aide")) {
            s.sendMessage("§cUn déplacement est en cours, patiente quelques secondes.");
            return true;
        }
        switch (sous) {
            case "ancre" -> {
                if (s instanceof Player p) ancrer(p);
                else s.sendMessage("§cÀ faire en jeu.");
            }
            case "apercu", "deplacer" -> {
                if (!(s instanceof Player p)) {
                    s.sendMessage("§cÀ faire en jeu, à l'endroit d'arrivée.");
                    return true;
                }
                if (!ancree) {
                    s.sendMessage("§cAucune ancre : §e/scene ancre §cà l'emplacement actuel de la scène.");
                    return true;
                }
                Integer rot = null;
                boolean garderAir = false;
                for (int i = 1; i < a.length; i++) {
                    if (a[i].equalsIgnoreCase("sans-air")) garderAir = true;
                    else try {
                        rot = Integer.parseInt(a[i]);
                    } catch (NumberFormatException e) {
                        s.sendMessage("§cRotation : 0, 90, 180 ou 270.");
                        return true;
                    }
                }
                Mouvement m = mouvementVers(p, rot, garderAir);
                if (m == null) return true;
                if (sous.equals("apercu")) {
                    apercu(p, m);
                    return true;
                }
                attente = m;
                attenteFin = System.currentTimeMillis() + 60_000;
                p.sendMessage("§6Déplacer la scène de §e" + m.dx() + " " + m.dy() + " " + m.dz() + "§6, rotation §e" + (m.quarts() * 90)
                        + "°§6" + (garderAir ? " (sans écraser avec l'air)" : "") + " ? §e/scene confirmer §6dans la minute.");
            }
            case "confirmer" -> {
                if (attente == null || System.currentTimeMillis() > attenteFin) {
                    s.sendMessage("§cRien à confirmer : relance §e/scene deplacer§c.");
                    return true;
                }
                Mouvement m = attente;
                attente = null;
                lancer(s, m, false);
            }
            case "annuler" -> {
                if (dernier == null) {
                    s.sendMessage("§cAucun déplacement à annuler depuis le dernier démarrage.");
                    return true;
                }
                lancer(s, dernier.inverse(), true);
            }
            case "doublons" -> doublons(s, a.length >= 2 && a[1].equalsIgnoreCase("retirer"));
            case "info" -> {
                if (!ancree) s.sendMessage("§7Aucune ancre.");
                else s.sendMessage("§6Ancre : §e" + monde + " " + ax + " " + ay + " " + az + "§6, regard " + nomRegard(lacet)
                        + "§6. Scène : §e" + x1 + " " + y1 + " " + z1 + " → " + x2 + " " + y2 + " " + z2);
            }
            default -> {
                s.sendMessage("§6WzScene §7— déplacer la scène et tous ses réglages");
                s.sendMessage("§e/scene ancre §7: sélection WorldEdit de toute la scène, puis à l'emplacement de référence (ex. derrière la platine), regard vers le public");
                s.sendMessage("§e/scene apercu [rotation] [sans-air] §7: depuis le nouvel emplacement, montre où la scène atterrit");
                s.sendMessage("§e/scene deplacer [rotation] [sans-air] §7puis §e/scene confirmer §7: déplace blocs, entités et réglages");
                s.sendMessage("§e/scene annuler §7: remet la scène à sa place précédente | §e/scene info");
                s.sendMessage("§e/scene doublons [retirer] §7: compte (ou enlève) le matériel posé deux fois au même endroit");
            }
        }
        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> c = new ArrayList<>();
        if (a.length == 1) c.addAll(List.of("ancre", "apercu", "deplacer", "confirmer", "annuler", "doublons", "info", "aide"));
        else if (a.length >= 2 && (a[0].equalsIgnoreCase("apercu") || a[0].equalsIgnoreCase("deplacer")))
            c.addAll(List.of("0", "90", "180", "270", "sans-air"));
        else if (a.length == 2 && a[0].equalsIgnoreCase("doublons")) c.add("retirer");
        String d = a[a.length - 1].toLowerCase(Locale.ROOT);
        c.removeIf(x -> !x.startsWith(d));
        return c;
    }
}
