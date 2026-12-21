package fr.wozorfoz.publik;

import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.datacomponent.item.DyedItemColor;
import org.bukkit.Bukkit;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.World;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabExecutor;
import org.bukkit.entity.Display;
import org.bukkit.entity.Entity;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.Transformation;
import org.joml.AxisAngle4f;
import org.joml.Vector3f;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;

/**
 * Bâtons lumineux du public : chaque joueur présent dans la fosse porte un bâton au-dessus de la tête, dont la
 * couleur suit le spectacle (couleur, flash, vague, arc-en-ciel, scintillement), comme les bracelets des grands concerts.
 *
 * Léger : une entité d'affichage par joueur, et un paquet seulement quand la couleur d'un bâton change.
 */
public final class PublicPlugin extends JavaPlugin implements TabExecutor, Listener {

    static final Map<String, Integer> RVB = new LinkedHashMap<>();
    static {
        RVB.put("blanc", 0xFFFFFF); RVB.put("rouge", 0xFF2020); RVB.put("orange", 0xFF8010); RVB.put("jaune", 0xFFE020);
        RVB.put("vert", 0x40FF40); RVB.put("cyan", 0x20E8FF); RVB.put("bleu_clair", 0x60B0FF); RVB.put("bleu", 0x2848FF);
        RVB.put("violet", 0x9A30FF); RVB.put("magenta", 0xFF30E0); RVB.put("rose", 0xFF80C0); RVB.put("or", 0xF0BE28);
    }
    static final String[] ARC = {"rouge", "orange", "jaune", "vert", "cyan", "bleu", "violet", "magenta"};
    static final int ETEINT = 0x3A3A40;

    private final Map<UUID, UUID> batons = new HashMap<>();       // joueur -> entité
    private final Map<UUID, Integer> affiche = new HashMap<>();   // entité -> couleur envoyée
    private final Set<UUID> refus = new HashSet<>();              // joueurs qui ont retiré leur bâton
    private NamespacedKey cle;

    // état du spectacle
    private boolean actif;          // les bâtons sont distribués
    private boolean allume;
    private int couleur = 0xFFFFFF;
    private String effet = "";      // "", vague, arcenciel, scintille, alterner
    private int c1, c2, pas = 10;
    private long t0, flashFin, tick;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        cle = new NamespacedKey(this, "baton");
        var c = getCommand("public");
        if (c != null) { c.setExecutor(this); c.setTabCompleter(this); }
        var b = getCommand("baton");
        if (b != null) b.setExecutor(this);
        getServer().getPluginManager().registerEvents(this, this);
        // nettoyage d'éventuels bâtons restés d'un arrêt brutal
        for (World w : Bukkit.getWorlds())
            for (Entity e : w.getEntitiesByClass(ItemDisplay.class))
                if (e.getPersistentDataContainer().has(cle, PersistentDataType.BYTE)) e.remove();
        getServer().getScheduler().runTaskTimer(this, this::boucle, 1L, 1L);
    }

    @Override
    public void onDisable() {
        for (UUID p : new ArrayList<>(batons.keySet())) retirer(p);
    }

    @EventHandler
    public void quitter(PlayerQuitEvent e) {
        retirer(e.getPlayer().getUniqueId());
    }

    // ---------------------------------------------------------------- zone de la fosse

    private boolean dansZone(Player p) {
        var z = getConfig().getConfigurationSection("zone");
        if (z == null) return true;                                   // sans zone : tout le monde
        Location l = p.getLocation();
        if (!l.getWorld().getName().equals(z.getString("monde", l.getWorld().getName()))) return false;
        double x1 = z.getDouble("x1"), x2 = z.getDouble("x2"), y1 = z.getDouble("y1"), y2 = z.getDouble("y2"),
                z1 = z.getDouble("z1"), z2 = z.getDouble("z2");
        return l.getX() >= Math.min(x1, x2) && l.getX() <= Math.max(x1, x2) + 1
                && l.getY() >= Math.min(y1, y2) - 2 && l.getY() <= Math.max(y1, y2) + 4
                && l.getZ() >= Math.min(z1, z2) && l.getZ() <= Math.max(z1, z2) + 1;
    }

    /** 0 (gauche vue de la scène… ou du public selon l'axe) à 1 : position dans la largeur de la zone, pour les vagues. */
    private double lateral(Player p) {
        var z = getConfig().getConfigurationSection("zone");
        if (z == null) return 0;
        boolean axeX = !"z".equalsIgnoreCase(getConfig().getString("axe-vague", "x"));
        double a = axeX ? z.getDouble("x1") : z.getDouble("z1"), b = axeX ? z.getDouble("x2") : z.getDouble("z2");
        double v = axeX ? p.getLocation().getX() : p.getLocation().getZ();
        double r = (v - Math.min(a, b)) / Math.max(1, Math.abs(b - a));
        return getConfig().getBoolean("inverser-vague", true) ? 1 - r : r;
    }

    // ---------------------------------------------------------------- bâtons

    private void donner(Player p) {
        if (batons.containsKey(p.getUniqueId())) return;
        ItemStack it = new ItemStack(Material.PAPER);
        var m = it.getItemMeta();
        m.setItemModel(NamespacedKey.fromString("wozorfoz:baton_lumineux"));
        it.setItemMeta(m);
        float h = (float) getConfig().getDouble("hauteur", 0.35), e = (float) getConfig().getDouble("taille", 0.8);
        ItemDisplay d = p.getWorld().spawn(p.getLocation(), ItemDisplay.class, x -> {
            x.setItemStack(it);
            x.setPersistent(false);
            x.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.FIXED);
            x.setTransformation(new Transformation(new Vector3f(0, h + 0.5f * e, 0), new AxisAngle4f(),
                    new Vector3f(e, e, e), new AxisAngle4f()));
            x.setViewRange((float) getConfig().getDouble("portee-affichage", 2.0));
            x.getPersistentDataContainer().set(cle, PersistentDataType.BYTE, (byte) 1);
        });
        p.addPassenger(d);
        batons.put(p.getUniqueId(), d.getUniqueId());
        affiche.remove(d.getUniqueId());
    }

    private void retirer(UUID joueur) {
        UUID id = batons.remove(joueur);
        if (id == null) return;
        Entity e = Bukkit.getEntity(id);
        if (e != null) e.remove();
        affiche.remove(id);
    }

    private void teindre(ItemDisplay d, int rvb, boolean lumineux) {
        Integer avant = affiche.get(d.getUniqueId());
        int cleCouleur = lumineux ? rvb : -1;
        if (avant != null && avant == cleCouleur) return;
        affiche.put(d.getUniqueId(), cleCouleur);
        ItemStack it = d.getItemStack();
        it.setData(DataComponentTypes.DYED_COLOR, DyedItemColor.dyedItemColor(Color.fromRGB(lumineux ? rvb : ETEINT)));
        d.setItemStack(it);
        d.setBrightness(lumineux ? new Display.Brightness(15, 15) : null);
    }

    private static int melange(int a, int b, double f) {
        int r = (int) (((a >> 16) & 255) * (1 - f) + ((b >> 16) & 255) * f);
        int g = (int) (((a >> 8) & 255) * (1 - f) + ((b >> 8) & 255) * f);
        int bl = (int) ((a & 255) * (1 - f) + (b & 255) * f);
        return (r << 16) | (g << 8) | bl;
    }

    private void boucle() {
        tick++;
        if (!actif) return;
        // distribution et ramassage toutes les 10 ticks
        if (tick % 10 == 0) {
            for (Player p : Bukkit.getOnlinePlayers()) {
                boolean veut = dansZone(p) && !refus.contains(p.getUniqueId()) && p.getGameMode() != org.bukkit.GameMode.SPECTATOR;
                if (veut) donner(p);
                else retirer(p.getUniqueId());
            }
            // rattache un bâton tombé (téléportation, monture…)
            for (var en : batons.entrySet()) {
                Player p = Bukkit.getPlayer(en.getKey());
                Entity d = Bukkit.getEntity(en.getValue());
                if (p != null && d != null && !p.getPassengers().contains(d)) {
                    d.teleport(p.getLocation());
                    p.addPassenger(d);
                }
            }
        }
        long e = tick - t0;
        for (var en : batons.entrySet()) {
            Player p = Bukkit.getPlayer(en.getKey());
            if (!(Bukkit.getEntity(en.getValue()) instanceof ItemDisplay d) || p == null) continue;
            if (!allume) { teindre(d, ETEINT, false); continue; }
            if (tick < flashFin) { teindre(d, 0xFFFFFF, true); continue; }
            int c = couleur;
            boolean on = true;
            switch (effet) {
                case "vague" -> {             // une bande claire qui traverse le public
                    double ph = ((double) e / Math.max(1, pas) - lateral(p)) % 1.0;
                    if (ph < 0) ph += 1;
                    double f = Math.max(0, 1 - Math.abs(ph - 0.5) * 4);
                    c = melange(c1, c2, f);
                }
                case "arcenciel" -> {
                    int i = (int) Math.floor((double) e / Math.max(1, pas) + lateral(p) * ARC.length);
                    c = RVB.get(ARC[((i % ARC.length) + ARC.length) % ARC.length]);
                }
                case "alterner" -> c = ((e / Math.max(1, pas)) + (lateral(p) < 0.5 ? 0 : 1)) % 2 == 0 ? c1 : c2;
                case "scintille" -> {
                    if (e % 2 == 0) on = ThreadLocalRandom.current().nextInt(100) >= getConfig().getInt("scintille-pourcent", 35);
                    else { continue; }
                }
                default -> { }
            }
            teindre(d, c, on);
        }
    }

    // ---------------------------------------------------------------- commandes

    private Integer couleurDe(CommandSender s, String n) {
        Integer v = RVB.get(n.toLowerCase(Locale.ROOT));
        if (v == null) s.sendMessage("§cCouleurs : " + String.join(", ", RVB.keySet()));
        return v;
    }

    private int entier(String[] a, int i, int def) {
        try { return a.length > i ? Integer.parseInt(a[i]) : def; } catch (NumberFormatException e) { return def; }
    }

    /** Appelé par WzScene : recale la zone de la fosse et l'axe des vagues si la scène a tourné. */
    private void sceneDeplacement(CommandSender s, String[] a) {
        Transfo t = Transfo.lire(a, 1);
        var z = getConfig().getConfigurationSection("zone");
        if (t == null || z == null) return;
        int x1 = z.getInt("x1"), y1 = z.getInt("y1"), z1 = z.getInt("z1");
        int x2 = z.getInt("x2"), y2 = z.getInt("y2"), z2 = z.getInt("z2");
        if (!t.dansBloc(z.getString("monde", ""), Math.floorDiv(x1 + x2, 2), Math.floorDiv(y1 + y2, 2), Math.floorDiv(z1 + z2, 2))) {
            s.sendMessage("§7WzPublic : zone de la fosse hors de la scène, inchangée.");
            return;
        }
        int[] c1 = t.bloc(x1, y1, z1), c2 = t.bloc(x2, y2, z2);
        z.set("x1", Math.min(c1[0], c2[0]));
        z.set("y1", Math.min(c1[1], c2[1]));
        z.set("z1", Math.min(c1[2], c2[2]));
        z.set("x2", Math.max(c1[0], c2[0]));
        z.set("y2", Math.max(c1[1], c2[1]));
        z.set("z2", Math.max(c1[2], c2[2]));
        boolean axeX = !"z".equalsIgnoreCase(getConfig().getString("axe-vague", "x"));
        double[] o = t.point(0, 0, 0), v = t.point(axeX ? 1 : 0, 0, axeX ? 0 : 1);
        double vx = v[0] - o[0], vz = v[2] - o[2];
        boolean nouveauX = Math.abs(vx) > Math.abs(vz);
        getConfig().set("axe-vague", nouveauX ? "x" : "z");
        if ((nouveauX ? vx : vz) < 0) getConfig().set("inverser-vague", !getConfig().getBoolean("inverser-vague", true));
        saveConfig();
        s.sendMessage("§7WzPublic : zone de la fosse recalée.");
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (cmd.getName().equals("baton")) {
            if (!(s instanceof Player p)) return true;
            if (refus.remove(p.getUniqueId())) s.sendMessage("§aTon bâton lumineux revient au prochain spectacle (ou tout de suite si un spectacle est en cours).");
            else {
                refus.add(p.getUniqueId());
                retirer(p.getUniqueId());
                s.sendMessage("§7Bâton lumineux retiré. §e/baton §7pour le reprendre.");
            }
            return true;
        }
        String sous = a.length == 0 ? "aide" : a[0].toLowerCase(Locale.ROOT);
        if (sous.equals("scene-preparer")) return true;
        if (sous.equals("scene-deplacer")) {
            sceneDeplacement(s, a);
            return true;
        }
        switch (sous) {
            case "distribuer" -> { actif = true; s.sendMessage("§aBâtons distribués au public de la fosse."); }
            case "ramasser" -> {
                actif = false; allume = false; effet = "";
                for (UUID p : new ArrayList<>(batons.keySet())) retirer(p);
                s.sendMessage("§aBâtons ramassés.");
            }
            case "allumer" -> {
                actif = true; allume = true;
                if (a.length > 1) { Integer c = couleurDe(s, a[1]); if (c == null) return true; couleur = c; }
            }
            case "eteindre" -> { allume = false; effet = ""; }
            case "couleur" -> {
                if (a.length < 2) { s.sendMessage("§c/public couleur <couleur>"); return true; }
                Integer c = couleurDe(s, a[1]); if (c == null) return true;
                couleur = c; allume = true; actif = true; effet = "";
            }
            case "flash" -> { actif = true; allume = true; flashFin = tick + entier(a, 1, 4); }
            case "vague", "alterner" -> {
                if (a.length < 3) { s.sendMessage("§c/public " + sous + " <couleur1> <couleur2> [ticks]"); return true; }
                Integer x = couleurDe(s, a[1]), y = couleurDe(s, a[2]); if (x == null || y == null) return true;
                c1 = x; c2 = y; pas = entier(a, 3, sous.equals("vague") ? 40 : 11); effet = sous; t0 = tick; allume = true; actif = true;
            }
            case "arcenciel" -> { pas = entier(a, 1, 6); effet = "arcenciel"; t0 = tick; allume = true; actif = true; }
            case "scintille" -> {
                if (a.length > 1) { Integer c = couleurDe(s, a[1]); if (c == null) return true; couleur = c; }
                effet = "scintille"; t0 = tick; allume = true; actif = true;
            }
            case "stop" -> effet = "";
            case "zone" -> {
                if (!(s instanceof Player p) || a.length < 2) { s.sendMessage("§c/public zone pos1|pos2 §7(à l'endroit voulu)"); return true; }
                String k = a[1].equals("pos1") ? "1" : "2";
                Location l = p.getLocation();
                getConfig().set("zone.monde", l.getWorld().getName());
                getConfig().set("zone.x" + k, l.getBlockX());
                getConfig().set("zone.y" + k, l.getBlockY());
                getConfig().set("zone.z" + k, l.getBlockZ());
                saveConfig();
                s.sendMessage("§aCoin " + k + " de la fosse : " + l.getBlockX() + " " + l.getBlockY() + " " + l.getBlockZ());
            }
            case "liste" -> s.sendMessage("§6" + batons.size() + " bâton(s) dans le public §7(" + refus.size() + " refus)");
            default -> {
                s.sendMessage("§6WzPublic §7— bâtons lumineux du public de la fosse");
                s.sendMessage("§e/public distribuer §7| §eramasser §7| §eallumer [couleur] §7| §eeteindre §7| §ecouleur <c> §7| §eflash [ticks]");
                s.sendMessage("§e/public vague <c1> <c2> [ticks] §7| §ealterner <c1> <c2> [ticks] §7| §earcenciel [ticks] §7| §escintille [c] §7| §estop");
                s.sendMessage("§e/public zone pos1|pos2 §7| §eliste §7— les joueurs peuvent retirer le leur avec §e/baton");
            }
        }
        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> c = new ArrayList<>();
        if (a.length == 1) c.addAll(List.of("distribuer", "ramasser", "allumer", "eteindre", "couleur", "flash", "vague", "alterner", "arcenciel", "scintille", "stop", "zone", "liste"));
        else if (a.length == 2 && a[0].equals("zone")) c.addAll(List.of("pos1", "pos2"));
        else if ((a.length == 2 && List.of("allumer", "couleur", "vague", "alterner", "scintille").contains(a[0]))
                || (a.length == 3 && List.of("vague", "alterner").contains(a[0]))) c.addAll(RVB.keySet());
        String d = a[a.length - 1].toLowerCase(Locale.ROOT);
        c.removeIf(x -> !x.startsWith(d));
        return c;
    }
}
