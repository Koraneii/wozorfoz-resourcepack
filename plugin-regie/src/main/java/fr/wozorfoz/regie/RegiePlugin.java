package fr.wozorfoz.regie;

import io.papermc.paper.event.player.PrePlayerAttackEntityEvent;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Bukkit;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.World;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabExecutor;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.BlockDisplay;
import org.bukkit.entity.Display;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Interaction;
import org.bukkit.entity.Player;
import org.bukkit.entity.TextDisplay;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.world.ChunkLoadEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.Transformation;
import org.joml.AxisAngle4f;
import org.joml.Vector3f;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import java.util.logging.Level;

/** Pupitre de boutons posé à plat : chaque bouton lance des commandes par-dessus la timeline en cours. */
public final class RegiePlugin extends JavaPlugin implements TabExecutor, Listener {

    private static final class Bouton {
        String nom;
        Material couleur;
        List<String> marche, arret;
        boolean confirmer;
        // état
        boolean actif;
        long dernier, demande;
        UUID touche;
    }

    private final List<Bouton> boutons = new ArrayList<>();
    private Location place;            // centre du pupitre, lacet = regard de l'opérateur
    private File fichier;
    private NamespacedKey cle;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        cle = new NamespacedKey(this, "bouton");
        fichier = new File(getDataFolder(), "pupitre.yml");
        lire();
        getServer().getPluginManager().registerEvents(this, this);
        var c = getCommand("regie");
        if (c != null) { c.setExecutor(this); c.setTabCompleter(this); }
        Bukkit.getScheduler().runTask(this, () -> { lirePlace(); poser(); });
    }

    @Override
    public void onDisable() {
        enlever();
    }

    private static List<String> commandes(Object o) {
        List<String> r = new ArrayList<>();
        if (o instanceof List<?> l) for (Object x : l) r.add(String.valueOf(x));
        else if (o != null) r.add(String.valueOf(o));
        r.replaceAll(x -> x.startsWith("/") ? x.substring(1) : x);
        return r;
    }

    private void lire() {
        boutons.clear();
        for (Map<?, ?> m : getConfig().getMapList("boutons")) {
            Bouton b = new Bouton();
            b.nom = String.valueOf(m.get("nom"));
            Material c = Material.matchMaterial(m.get("couleur") + "_concrete");
            b.couleur = c == null ? Material.GRAY_CONCRETE : c;
            b.marche = commandes(m.get("commandes"));
            b.arret = commandes(m.get("commandes-arret"));
            b.confirmer = Boolean.TRUE.equals(m.get("confirmer"));
            boutons.add(b);
        }
    }

    private void lirePlace() {
        if (!fichier.exists()) return;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(fichier);
        World w = Bukkit.getWorld(y.getString("monde", ""));
        if (w != null) place = new Location(w, y.getDouble("x"), y.getDouble("y"), y.getDouble("z"), (float) y.getDouble("lacet"), 0);
    }

    private void sauverPlace() {
        YamlConfiguration y = new YamlConfiguration();
        if (place != null) {
            y.set("monde", place.getWorld().getName());
            y.set("x", place.getX()); y.set("y", place.getY()); y.set("z", place.getZ());
            y.set("lacet", place.getYaw());
        }
        try {
            y.save(fichier);
        } catch (IOException e) {
            getLogger().log(Level.WARNING, "Sauvegarde de pupitre.yml impossible", e);
        }
    }

    // ---------------------------------------------------------------- pupitre

    private void enlever() {
        for (World w : Bukkit.getWorlds())
            for (Entity e : w.getEntities()) if (e.getScoreboardTags().contains("wzr_pupitre")) e.remove();
    }

    /** Point du pupitre : d = vers la droite de l'opérateur, a = vers l'avant. */
    private Location point(double d, double a) {
        double r = Math.toRadians(place.getYaw());
        double ax = -Math.sin(r), az = Math.cos(r);
        return new Location(place.getWorld(), place.getX() + a * ax - d * az, place.getY(), place.getZ() + a * az + d * ax, place.getYaw(), 0);
    }

    private void poser() {
        enlever();
        if (place == null || !place.isChunkLoaded()) return;
        int col = Math.max(1, getConfig().getInt("colonnes", 4)), lig = (boutons.size() + col - 1) / col;
        double t = getConfig().getDouble("taille", 0.24), pas = t * 1.12;
        World w = place.getWorld();
        // fond du pupitre
        w.spawn(point(0, 0), BlockDisplay.class, x -> {
            preparer(x);
            x.setBlock(Material.BLACK_CONCRETE.createBlockData());
            dalle(x, (float) (col * pas + t * 0.25), 0.03f, (float) (lig * pas + t * 0.25));
        });
        for (int i = 0; i < boutons.size(); i++) {
            Bouton b = boutons.get(i);
            final int n = i;
            double d = (i % col - (col - 1) / 2.0) * pas, a = ((lig - 1) / 2.0 - i / col) * pas;
            Location l = point(d, a);
            b.touche = w.spawn(l.clone().add(0, 0.03, 0), BlockDisplay.class, x -> {
                preparer(x);
                x.setBlock(b.couleur.createBlockData());
                dalle(x, (float) t, 0.04f, (float) t);
            }).getUniqueId();
            Location lt = l.clone().add(0, 0.075, 0);
            lt.setYaw(place.getYaw() + 180);
            lt.setPitch(-90);                       // couché, lisible par l'opérateur
            w.spawn(lt, TextDisplay.class, x -> {
                preparer(x);
                boolean clair = List.of("WHITE", "YELLOW", "LIME", "LIGHT_GRAY", "LIGHT_BLUE", "PINK", "ORANGE").stream()
                        .anyMatch(k -> b.couleur.name().equals(k + "_CONCRETE"));
                x.text(Component.text(b.nom, clair ? NamedTextColor.BLACK : NamedTextColor.WHITE).decorate(TextDecoration.BOLD));
                x.setBackgroundColor(Color.fromARGB(0, 0, 0, 0));
                x.setBillboard(Display.Billboard.FIXED);
                x.setBrightness(new Display.Brightness(15, 15));
                // une ligne fait environ 6 pixels par lettre, 1/40 de bloc par pixel
                float e = (float) Math.min(0.45, t * 0.9 * 40 / Math.max(18, b.nom.length() * 7));
                x.setTransformation(new Transformation(new Vector3f(0, -0.125f * e, 0), new AxisAngle4f(), new Vector3f(e, e, e), new AxisAngle4f()));
            });
            w.spawn(l, Interaction.class, x -> {
                x.setPersistent(false);
                x.addScoreboardTag("wzr_pupitre");
                x.setInteractionWidth((float) t);
                x.setInteractionHeight(0.1f);
                x.setResponsive(true);
                x.getPersistentDataContainer().set(cle, PersistentDataType.INTEGER, n);
            });
            eclairer(b);
        }
    }

    private void preparer(Display x) {
        x.setPersistent(false);
        x.addScoreboardTag("wzr_pupitre");
        x.setViewRange(0.4f);
    }

    private static void dalle(BlockDisplay x, float l, float h, float p) {
        x.setTransformation(new Transformation(new Vector3f(-l / 2, 0, -p / 2), new AxisAngle4f(), new Vector3f(l, h, p), new AxisAngle4f()));
    }

    /** Un interrupteur en marche brille ; les autres boutons restent à mi-lumière, lisibles dans le noir. */
    private void eclairer(Bouton b) {
        if (b.touche != null && Bukkit.getEntity(b.touche) instanceof BlockDisplay x) {
            x.setBlock(b.couleur.createBlockData());
            int n = b.actif ? 15 : 7;
            x.setBrightness(new Display.Brightness(n, n));
        }
    }

    @EventHandler
    public void chargement(ChunkLoadEvent e) {
        if (place != null && e.getWorld().equals(place.getWorld()) && e.getChunk().getX() == place.getBlockX() >> 4
                && e.getChunk().getZ() == place.getBlockZ() >> 4) Bukkit.getScheduler().runTask(this, this::poser);
    }

    // ---------------------------------------------------------------- appuis

    @EventHandler
    public void clicDroit(PlayerInteractEntityEvent e) {
        if (e.getHand() == EquipmentSlot.HAND && appui(e.getPlayer(), e.getRightClicked())) e.setCancelled(true);
    }

    @EventHandler
    public void clicGauche(PrePlayerAttackEntityEvent e) {
        if (appui(e.getPlayer(), e.getAttacked())) e.setCancelled(true);
    }

    private boolean appui(Player p, Entity cible) {
        Integer i = cible.getPersistentDataContainer().get(cle, PersistentDataType.INTEGER);
        if (i == null || i >= boutons.size()) return false;
        if (!p.hasPermission("wzregie.jouer")) {
            p.sendActionBar(Component.text("Ce pupitre est réservé à la régie.", NamedTextColor.RED));
            return true;
        }
        Bouton b = boutons.get(i);
        long t = System.currentTimeMillis();
        if (t - b.dernier < 150) return true;          // clic maintenu ou double envoi
        b.dernier = t;
        if (b.confirmer && t - b.demande > 3000) {
            b.demande = t;
            p.sendActionBar(Component.text(b.nom + " : appuie encore pour confirmer", NamedTextColor.GOLD));
            p.playSound(p.getLocation(), Sound.BLOCK_NOTE_BLOCK_HAT, 0.6f, 1f);
            return true;
        }
        b.demande = 0;
        boolean interrupteur = !b.arret.isEmpty();
        if (interrupteur) b.actif = !b.actif;
        for (String c : interrupteur && !b.actif ? b.arret : b.marche) {
            try {
                Bukkit.dispatchCommand(Bukkit.getConsoleSender(), c);
            } catch (RuntimeException ex) {
                getLogger().log(Level.WARNING, "Commande en erreur : " + c, ex);
                p.sendMessage("§cCommande en erreur : " + c);
            }
        }
        p.playSound(p.getLocation(), Sound.BLOCK_STONE_BUTTON_CLICK_ON, 0.6f, b.actif ? 1.4f : 1.1f);
        p.sendActionBar(Component.text(b.nom + (interrupteur ? b.actif ? " : marche" : " : arrêt" : ""), NamedTextColor.GREEN));
        if (b.touche != null && Bukkit.getEntity(b.touche) instanceof BlockDisplay x) {
            x.setBlock(Material.WHITE_CONCRETE.createBlockData());
            x.setBrightness(new Display.Brightness(15, 15));
            Bukkit.getScheduler().runTaskLater(this, () -> eclairer(b), 3L);
        }
        return true;
    }

    // ---------------------------------------------------------------- commandes

    private void sceneDeplacement(String[] a) {
        Transfo t = Transfo.lire(a, 1);
        if (t == null || place == null || !t.dans(place)) return;
        enlever();
        if (a[0].equalsIgnoreCase("scene-preparer")) return;
        place = t.location(place);
        sauverPlace();
        poser();
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        String sous = a.length == 0 ? "aide" : a[0].toLowerCase(Locale.ROOT);
        switch (sous) {
            case "scene-preparer", "scene-deplacer" -> sceneDeplacement(a);
            case "installer" -> {
                if (!(s instanceof Player p)) { s.sendMessage("§cÀ faire en jeu."); return true; }
                float lacet = Math.round(p.getLocation().getYaw() / 90f) * 90f;
                place = p.getLocation();
                place.setYaw(lacet);
                place.setPitch(0);
                place = point(0, getConfig().getDouble("distance", 0.95)).add(0, getConfig().getDouble("hauteur", 0.92), 0);
                sauverPlace();
                poser();
                s.sendMessage("§aPupitre installé devant toi. Pour l'ajuster : §e/regie decaler <droite> <haut> <avant> §7(en blocs, ex. 0.2 0 -0.1)");
            }
            case "decaler" -> {
                if (place == null || a.length < 4) { s.sendMessage("§c/regie decaler <droite> <haut> <avant>"); return true; }
                try {
                    double d = Double.parseDouble(a[1].replace(',', '.')), h = Double.parseDouble(a[2].replace(',', '.')), av = Double.parseDouble(a[3].replace(',', '.'));
                    place = point(d, av).add(0, h, 0);
                } catch (NumberFormatException e) { s.sendMessage("§cTrois nombres attendus."); return true; }
                sauverPlace();
                poser();
                s.sendMessage("§aPupitre décalé.");
            }
            case "retirer" -> { enlever(); place = null; sauverPlace(); s.sendMessage("§aPupitre retiré."); }
            case "recharger", "reload" -> { reloadConfig(); lire(); poser(); s.sendMessage("§a" + boutons.size() + " bouton(s)."); }
            default -> {
                s.sendMessage("§6WzRegie §7— pupitre de boutons ; les boutons se règlent dans config.yml");
                s.sendMessage("§e/regie installer §7: devant toi, à la place de l'opérateur §8| §edecaler <droite> <haut> <avant>");
                s.sendMessage("§e/regie recharger §8| §eretirer");
            }
        }
        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> c = new ArrayList<>(a.length == 1 ? List.of("installer", "decaler", "recharger", "retirer", "aide") : List.of());
        c.removeIf(x -> !x.startsWith(a[a.length - 1].toLowerCase(Locale.ROOT)));
        return c;
    }
}
