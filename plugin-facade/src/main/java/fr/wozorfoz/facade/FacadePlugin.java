package fr.wozorfoz.facade;

import io.papermc.paper.event.packet.PlayerChunkLoadEvent;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.data.BlockData;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerChangedWorldEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.Vector;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Projecteurs de façade : des lyres immobiles au pied d'un bâtiment, avec une vraie lumière sur ses murs. */
public final class FacadePlugin extends JavaPlugin implements Listener {
    private static final Map<String, Material> COULEURS = new LinkedHashMap<>();
    static {
        String[][] c = {{"blanc", "WHITE"}, {"rouge", "RED"}, {"orange", "ORANGE"}, {"jaune", "YELLOW"}, {"vert", "LIME"}, {"cyan", "CYAN"},
                {"bleu_clair", "LIGHT_BLUE"}, {"bleu", "BLUE"}, {"violet", "PURPLE"}, {"magenta", "MAGENTA"}, {"rose", "PINK"}};
        for (String[] x : c) COULEURS.put(x[0], Material.valueOf(x[1] + "_STAINED_GLASS_PANE"));
    }

    private final Map<String, Spot> spots = new LinkedHashMap<>();
    private final Map<Location, Integer> fond = new LinkedHashMap<>();
    private final Lumieres lumieres = new Lumieres();
    private final Map<String, BlockData> cones = new HashMap<>();
    private boolean allume;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        // au premier tick : les mondes de Multiverse sont alors tous chargés
        Bukkit.getScheduler().runTask(this, this::charger);
        Bukkit.getPluginManager().registerEvents(this, this);
        Bukkit.getScheduler().runTaskTimer(this, this::avancer, 20, 10);
    }

    @Override
    public void onDisable() {
        lumieres.eteindre();
        for (Spot s : spots.values()) s.retirer();
    }

    float taille() {
        return (float) getConfig().getDouble("taille-lyre", 1.6);
    }

    /** Longueur du départ de faisceau, en blocs. */
    double longueur() {
        return Math.max(1, getConfig().getDouble("longueur", 9));
    }

    /** Vitre en croix et sous l'eau : le resource pack la redessine en cône doux. */
    BlockData cone(String couleur) {
        return cones.computeIfAbsent(couleur, k -> Bukkit.createBlockData(COULEURS.getOrDefault(k, Material.WHITE_STAINED_GLASS_PANE), "[north=true,east=true,south=true,west=true,waterlogged=true]"));
    }

    private World lieu() {
        return spots.isEmpty() ? fond.isEmpty() ? null : fond.keySet().iterator().next().getWorld() : spots.values().iterator().next().monde();
    }

    private boolean doitBriller() {
        String m = getConfig().getString("mode", "auto");
        if (m.equals("on")) return true;
        World w = lieu();
        if (m.equals("off") || w == null) return false;
        long t = w.getTime(), soir = getConfig().getLong("soir", 12600), matin = getConfig().getLong("matin", 23300);
        return soir <= matin ? t >= soir && t < matin : t >= soir || t < matin;
    }

    private void avancer() {
        if (spots.isEmpty() && fond.isEmpty()) return;
        allume = doitBriller();
        for (Spot s : spots.values()) s.appliquer(this, allume);
        Map<Location, Integer> voulues = new HashMap<>();
        if (allume) {
            int nf = getConfig().getInt("niveau-fond", 13), nt = getConfig().getInt("niveau-faisceau", 13);
            if (nf > 0) fond.forEach((l, n) -> voulues.put(l, Math.max(1, Math.min(15, Math.round(n * nf / 13f)))));
            if (nt > 0) for (Spot s : spots.values()) if (s.touche != null) voulues.merge(s.touche.getLocation(), nt, Math::max);
        }
        int portee = getConfig().getInt("portee", 144);
        for (Player j : Bukkit.getOnlinePlayers()) lumieres.montrer(j, voulues, portee, false);
    }

    @EventHandler
    public void recevoirTroncon(PlayerChunkLoadEvent e) {
        lumieres.oublier(e.getPlayer().getUniqueId(), e.getChunk().getX(), e.getChunk().getZ());
    }

    @EventHandler
    public void quitter(PlayerQuitEvent e) {
        lumieres.oublier(e.getPlayer().getUniqueId());
    }

    @EventHandler
    public void changerMonde(PlayerChangedWorldEvent e) {
        lumieres.oublier(e.getPlayer().getUniqueId());
    }

    // ---------------------------------------------------------------- fichier

    private File fichier() {
        return new File(getDataFolder(), "spots.yml");
    }

    private static String ecrire(Vector v) {
        return String.format(Locale.ROOT, "%.2f,%.2f,%.2f", v.getX(), v.getY(), v.getZ());
    }

    private static Vector lire(String s) {
        String[] p = s.split(",");
        return new Vector(Double.parseDouble(p[0]), Double.parseDouble(p[1]), Double.parseDouble(p[2]));
    }

    private void sauver() {
        YamlConfiguration y = new YamlConfiguration();
        for (Spot s : spots.values()) {
            String c = "spots." + s.nom + ".";
            y.set(c + "groupe", s.groupe);
            y.set(c + "monde", s.monde);
            y.set(c + "bloc", s.x + "," + s.y + "," + s.z);
            y.set(c + "but", ecrire(s.but));
            y.set(c + "couleur", s.couleur);
        }
        List<String> l = new ArrayList<>();
        fond.forEach((f, n) -> l.add(f.getWorld().getName() + "," + f.getBlockX() + "," + f.getBlockY() + "," + f.getBlockZ() + "," + n));
        y.set("fond", l);
        try {
            y.save(fichier());
        } catch (IOException e) {
            getLogger().warning("spots.yml non enregistré : " + e.getMessage());
        }
    }

    private void charger() {
        YamlConfiguration y = YamlConfiguration.loadConfiguration(fichier());
        ConfigurationSection t = y.getConfigurationSection("spots");
        if (t != null) for (String nom : t.getKeys(false)) {
            ConfigurationSection c = t.getConfigurationSection(nom);
            if (c == null) continue;
            try {
                Spot s = new Spot();
                Vector v = lire(c.getString("bloc", ""));
                s.nom = nom;
                s.groupe = c.getString("groupe", "");
                s.monde = c.getString("monde", "");
                s.x = v.getBlockX();
                s.y = v.getBlockY();
                s.z = v.getBlockZ();
                s.but = lire(c.getString("but", c.getString("a", "")));   // « a » : fichiers de la 1.1
                s.couleur = c.getString("couleur", "blanc");
                spots.put(nom, s);
            } catch (RuntimeException e) {
                getLogger().warning("Projecteur « " + nom + " » illisible dans spots.yml, ignoré.");
            }
        }
        for (String l : y.getStringList("fond")) {
            String[] p = l.split(",");
            World w = p.length >= 4 ? Bukkit.getWorld(p[0]) : null;
            if (w != null) fond.put(new Location(w, Integer.parseInt(p[1]), Integer.parseInt(p[2]), Integer.parseInt(p[3])), p.length > 4 ? Integer.parseInt(p[4]) : 11);
        }
    }

    // ---------------------------------------------------------------- commandes

    private List<Spot> cible(CommandSender s, String c) {
        List<Spot> l = new ArrayList<>();
        for (Spot x : spots.values()) if (c.equalsIgnoreCase("tout") || x.nom.equalsIgnoreCase(c) || x.groupe.equalsIgnoreCase(c)) l.add(x);
        if (l.isEmpty()) s.sendMessage("§cAucun projecteur pour « " + c + " ». Voir §e/facade liste");
        return l;
    }

    private void mode(CommandSender s, String m, String texte) {
        getConfig().set("mode", m);
        saveConfig();
        s.sendMessage(texte);
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        String sous = a.length == 0 ? "aide" : a[0].toLowerCase(Locale.ROOT);
        switch (sous) {
            case "auto" -> mode(s, "auto", "§aProjecteurs de façade : allumés la nuit.");
            case "allumer" -> mode(s, "on", "§aProjecteurs de façade allumés, de jour comme de nuit. §7Retour au réglage normal : §e/facade auto");
            case "eteindre" -> mode(s, "off", "§aProjecteurs de façade éteints. §7Pour les rendre à la nuit : §e/facade auto");
            case "hall" -> hall(s);
            case "ajouter" -> ajouter(s, a);
            case "viser" -> viser(s, a);
            case "retirer" -> {
                if (a.length < 2) {
                    s.sendMessage("§c/facade retirer <nom|groupe|tout>");
                    return true;
                }
                List<Spot> l = cible(s, a[1]);
                for (Spot x : l) {
                    x.retirer();
                    spots.remove(x.nom);
                }
                if (a[1].equalsIgnoreCase("tout")) fond.clear();
                sauver();
                if (!l.isEmpty()) s.sendMessage("§a" + l.size() + " projecteur(s) retiré(s).");
            }
            case "couleur" -> {
                String c = a.length >= 3 ? a[2].toLowerCase(Locale.ROOT) : "";
                if (!COULEURS.containsKey(c)) {
                    s.sendMessage("§c/facade couleur <nom|groupe|tout> <" + String.join("|", COULEURS.keySet()) + ">");
                    return true;
                }
                for (Spot x : cible(s, a[1])) x.couleur = c;
                sauver();
            }
            case "niveau" -> {
                Double n = a.length >= 3 ? nombre(a[2]) : null;
                if (n == null || !List.of("faisceau", "fond").contains(a[1].toLowerCase(Locale.ROOT))) {
                    s.sendMessage("§c/facade niveau <faisceau|fond> <0-15>");
                    return true;
                }
                getConfig().set("niveau-" + a[1].toLowerCase(Locale.ROOT), (int) Math.max(0, Math.min(15, n)));
                saveConfig();
                s.sendMessage("§aNiveau réglé.");
            }
            case "liste" -> {
                s.sendMessage("§6" + spots.size() + " projecteur(s), " + fond.size() + " point(s) de lumière de fond, mode " + getConfig().getString("mode") + (allume ? " §7(allumés)" : " §7(éteints)"));
                for (Spot x : spots.values())
                    s.sendMessage("§e" + x.nom + " §7[" + x.groupe + "] " + x.couleur + " (" + x.x + " " + x.y + " " + x.z + ")");
            }
            default -> aide(s);
        }
        return true;
    }

    private static Double nombre(String v) {
        try {
            return Double.parseDouble(v.replace(',', '.'));
        } catch (NumberFormatException e) {
            return null;
        }
    }

    private void hall(CommandSender s) {
        if (!(s instanceof Player j)) {
            s.sendMessage("§cÀ faire en jeu, devant l'entrée du hall.");
            return;
        }
        Location o = Hall.trouver(j.getLocation());
        if (o == null) {
            s.sendMessage("§cJe ne trouve pas la rosace de la façade. Place-toi au sol, à moins de 40 blocs devant l'entrée du hall.");
            return;
        }
        // enlève l'installation précédente du hall
        spots.values().removeIf(x -> {
            boolean vieux = List.of("facade", "ciel", "coupole").contains(x.groupe) && (x.nom.endsWith("_n") || x.nom.endsWith("_s"));
            if (vieux) x.retirer();
            return vieux;
        });
        for (Spot x : Hall.spots(o)) {
            Spot vieux = spots.put(x.nom, x);
            if (vieux != null) vieux.retirer();
        }
        getConfig().set("niveau-fond", 13);
        saveConfig();
        fond.clear();
        fond.putAll(Hall.fond(o));
        sauver();
        s.sendMessage("§aHall trouvé : " + Hall.spots(o).size() + " projecteurs et " + fond.size() + " points de lumière de fond.");
        s.sendMessage("§7Allumés la nuit. Pour voir tout de suite : §e/time set night §7ou §e/facade allumer");
    }

    private void ajouter(CommandSender s, String[] a) {
        if (!(s instanceof Player j) || a.length < 2) {
            s.sendMessage("§c/facade ajouter <nom> [groupe] §7(en jeu : la lyre se pose à tes pieds et vise le bloc que tu regardes)");
            return;
        }
        Block b = j.getTargetBlockExact(120);
        if (b == null) {
            s.sendMessage("§cRegarde un bloc du mur à éclairer (120 blocs au maximum).");
            return;
        }
        Location l = j.getLocation();
        Spot x = new Spot();
        x.nom = a[1];
        x.groupe = a.length >= 3 ? a[2] : "facade";
        x.monde = l.getWorld().getName();
        x.x = l.getBlockX();
        x.y = l.getBlockY();
        x.z = l.getBlockZ();
        x.but = b.getLocation().toCenterLocation().toVector();
        Spot vieux = spots.put(x.nom, x);
        if (vieux != null) vieux.retirer();
        sauver();
        s.sendMessage("§aProjecteur « " + x.nom + " » posé. §7Pour changer sa visée : regarde un autre bloc, puis §e/facade viser " + x.nom);
    }

    private void viser(CommandSender s, String[] a) {
        Spot x = a.length >= 2 ? spots.get(a[1]) : null;
        if (!(s instanceof Player j) || x == null) {
            s.sendMessage("§c/facade viser <nom> §7(en regardant le bloc à viser)");
            return;
        }
        Block b = j.getTargetBlockExact(120);
        if (b == null) {
            s.sendMessage("§cAucun bloc en vue.");
            return;
        }
        x.but = b.getLocation().toCenterLocation().toVector();
        x.retirer();                                // reposée et réorientée au prochain passage
        sauver();
        s.sendMessage("§a« " + x.nom + " » vise maintenant ce bloc.");
    }

    private static void aide(CommandSender s) {
        s.sendMessage("§6WzFacade §7— éclairage de façade la nuit");
        s.sendMessage("§e/facade hall §7: installe tout devant le hall des événements (à faire devant l'entrée)");
        s.sendMessage("§e/facade auto §7| §eallumer §7| §eeteindre §7: la nuit seulement, toujours, jamais");
        s.sendMessage("§e/facade couleur <cible> <couleur> §7| §eniveau <faisceau|fond> <0-15>");
        s.sendMessage("§e/facade ajouter <nom> [groupe] §7| §eviser <nom> §7| §eretirer <cible> §7| §eliste");
        s.sendMessage("§7Cible : un nom, un groupe (facade, coupole) ou tout");
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> c = new ArrayList<>();
        if (a.length == 1) c.addAll(List.of("hall", "auto", "allumer", "eteindre", "couleur", "niveau", "ajouter", "viser", "retirer", "liste"));
        else if (a.length == 2 && a[0].equalsIgnoreCase("niveau")) c.addAll(List.of("faisceau", "fond"));
        else if (a.length == 2 && List.of("couleur", "viser", "retirer").contains(a[0].toLowerCase(Locale.ROOT))) {
            c.add("tout");
            for (Spot x : spots.values()) {
                if (!c.contains(x.groupe)) c.add(x.groupe);
                c.add(x.nom);
            }
        } else if (a.length == 3 && a[0].equalsIgnoreCase("couleur")) c.addAll(COULEURS.keySet());
        String d = a[a.length - 1].toLowerCase(Locale.ROOT);
        c.removeIf(x -> !x.toLowerCase(Locale.ROOT).startsWith(d));
        return c;
    }
}
