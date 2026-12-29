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
import java.util.LinkedHashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/** Éclairage d'un bâtiment et de ses abords : spots encastrés, lumière sur les murs, lampadaires, avec fondu. */
public final class FacadePlugin extends JavaPlugin implements Listener {
    private static final int PAS = 2;               // ticks entre deux étapes d'un fondu
    private static final List<String> PARVIS = List.of("lampadaires", "bassins", "allee", "arbres");
    private static final Map<String, Material> COULEURS = new LinkedHashMap<>();
    private static final Map<String, Integer> RVB = new HashMap<>();
    static {
        Object[][] c = {{"blanc", "WHITE", 0xFFF6E4}, {"rouge", "RED", 0xFF2020}, {"orange", "ORANGE", 0xFF8010}, {"jaune", "YELLOW", 0xFFE020},
                {"vert", "LIME", 0x40FF40}, {"cyan", "CYAN", 0x20E8FF}, {"bleu_clair", "LIGHT_BLUE", 0x60B0FF}, {"bleu", "BLUE", 0x2848FF},
                {"violet", "PURPLE", 0x9A30FF}, {"magenta", "MAGENTA", 0xFF30E0}, {"rose", "PINK", 0xFF80C0}};
        for (Object[] x : c) {
            COULEURS.put((String) x[0], Material.valueOf(x[1] + "_STAINED_GLASS_PANE"));
            RVB.put((String) x[0], (Integer) x[2]);
        }
    }

    private final Map<String, Spot> spots = new LinkedHashMap<>();
    private final List<Point> fond = new ArrayList<>();
    private final List<Lampe> lampes = new ArrayList<>();
    private final Map<String, Groupe> groupes = new LinkedHashMap<>();
    private final Lumieres lumieres = new Lumieres();
    private final Map<String, BlockData> cones = new HashMap<>();
    private long tick;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        // au premier tick : les mondes de Multiverse sont alors tous chargés
        Bukkit.getScheduler().runTask(this, this::charger);
        Bukkit.getPluginManager().registerEvents(this, this);
        Bukkit.getScheduler().runTaskTimer(this, this::avancer, 20, PAS);
    }

    @Override
    public void onDisable() {
        lumieres.eteindre();
        for (Spot s : spots.values()) s.retirer();
        for (Lampe l : lampes) l.retirer();
    }

    static int rvb(String couleur) {
        return RVB.getOrDefault(couleur, 0xFFFFFF);
    }

    /** Vitre en croix et sous l'eau : le resource pack la redessine en cône doux. */
    BlockData cone(String couleur) {
        return cones.computeIfAbsent(couleur, k -> Bukkit.createBlockData(COULEURS.getOrDefault(k, Material.WHITE_STAINED_GLASS_PANE), "[north=true,east=true,south=true,west=true,waterlogged=true]"));
    }

    private Groupe groupe(String nom) {
        return groupes.computeIfAbsent(nom, k -> new Groupe(k, getConfig().getString("groupes." + k + ".mode", getConfig().getString("mode", "auto")),
                getConfig().getInt("groupes." + k + ".niveau", 15)));
    }

    /** Tous les groupes utilisés, dans l'ordre. */
    private Set<String> noms() {
        Set<String> n = new LinkedHashSet<>();
        for (Spot s : spots.values()) n.add(s.groupe);
        for (Point p : fond) n.add(p.groupe());
        for (Lampe l : lampes) n.add(l.groupe);
        return n;
    }

    private World lieu() {
        if (!spots.isEmpty()) return spots.values().iterator().next().monde();
        return !lampes.isEmpty() ? Bukkit.getWorld(lampes.getFirst().monde) : fond.isEmpty() ? null : Bukkit.getWorld(fond.getFirst().monde());
    }

    private boolean doitBriller(String mode, World w) {
        if (mode.equals("on")) return true;
        if (mode.equals("off") || w == null) return false;
        long t = w.getTime(), soir = getConfig().getLong("soir", 12600), matin = getConfig().getLong("matin", 23300);
        return soir <= matin ? t >= soir && t < matin : t >= soir || t < matin;
    }

    private void avancer() {
        tick += PAS;
        if (spots.isEmpty() && fond.isEmpty() && lampes.isEmpty()) return;
        World w = lieu();
        boolean bouge = false;
        for (Groupe g : groupes.values()) {
            boolean veut = doitBriller(g.mode, w);
            if (veut != g.veut) {
                g.veut = veut;
                g.duree = g.prochaineDuree != null ? g.prochaineDuree : getConfig().getDouble("fondu", 3);
                g.prochaineDuree = null;
                bouge = true;
                // les faisceaux partent avant la première étape : ils ont besoin de la durée entière
                for (Spot s : spots.values()) if (s.groupe.equals(g.nom)) s.appliquer(this, g);
            }
            if (g.enFondu()) {
                g.avancer(PAS);
                bouge = true;
            }
        }
        if (!bouge && tick % 10 != 0) return;
        Map<Location, BlockData> voulues = new HashMap<>();
        for (Lampe l : lampes) l.appliquer(groupe(l.groupe), voulues);
        Map<Point, Integer> points = new HashMap<>();
        for (Point p : fond) points.put(p, groupe(p.groupe()).lumiere(p.niveau()));
        for (Spot s : spots.values()) {
            Groupe g = groupe(s.groupe);
            s.appliquer(this, g);
            if (s.touche > 0 && s.impact != null)
                points.put(new Point(s.monde, s.impact.getX(), s.impact.getY(), s.impact.getZ(), s.touche, s.groupe), g.lumiere(s.touche));
        }
        Map<Location, Integer> forts = new HashMap<>();
        points.forEach((p, n) -> {
            World m = Bukkit.getWorld(p.monde());
            if (m != null && n > 0) forts.merge(new Location(m, p.x(), p.y(), p.z()), n, Math::max);
        });
        forts.forEach((l, n) -> voulues.putIfAbsent(l, Lumieres.bloc(n, false)));
        int portee = getConfig().getInt("portee", 144);
        // toutes les 10 s, tout est renvoyé : un clic sur une lampe fait revenir le vrai bloc chez le joueur
        for (Player j : Bukkit.getOnlinePlayers()) lumieres.montrer(j, voulues, portee, tick % 200 == 0);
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

    private static String ecrire(double x, double y, double z) {
        return String.format(Locale.ROOT, "%.3f,%.3f,%.3f", x, y, z);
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
            y.set(c + "position", ecrire(s.x, s.y, s.z));
            y.set(c + "but", ecrire(s.but.getX(), s.but.getY(), s.but.getZ()));
            y.set(c + "couleur", s.couleur);
            y.set(c + "taille", s.taille);
            y.set(c + "longueur", s.longueur);
            y.set(c + "lumiere", s.touche);
        }
        List<String> l = new ArrayList<>(), m = new ArrayList<>();
        for (Point p : fond) l.add(p.monde() + "," + p.x() + "," + p.y() + "," + p.z() + "," + p.niveau() + "," + p.groupe());
        for (Lampe p : lampes) m.add(p.monde + "," + p.x + "," + p.y + "," + p.z + "," + p.groupe);
        y.set("fond", l);
        y.set("lampes", m);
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
                // « bloc » et « a » : fichiers des versions 1.0 à 1.2
                Vector v = c.contains("position") ? lire(c.getString("position", "")) : lire(c.getString("bloc", "")).add(new Vector(.5, 0, .5));
                s.nom = nom;
                s.groupe = c.getString("groupe", "facade");
                s.monde = c.getString("monde", "");
                s.x = v.getX();
                s.y = v.getY();
                s.z = v.getZ();
                s.but = lire(c.getString("but", c.getString("a", "")));
                s.couleur = c.getString("couleur", "blanc");
                s.taille = (float) c.getDouble("taille", 1);
                s.longueur = c.getDouble("longueur", 7);
                s.touche = c.getInt("lumiere", 13);
                spots.put(nom, s);
            } catch (RuntimeException e) {
                getLogger().warning("Spot « " + nom + " » illisible dans spots.yml, ignoré.");
            }
        }
        for (String l : y.getStringList("fond")) {
            String[] p = l.split(",");
            if (p.length < 5) continue;
            fond.add(new Point(p[0], Integer.parseInt(p[1]), Integer.parseInt(p[2]), Integer.parseInt(p[3]), Integer.parseInt(p[4]), p.length > 5 ? p[5] : "facade"));
        }
        for (String l : y.getStringList("lampes")) {
            String[] p = l.split(",");
            if (p.length == 5) lampes.add(new Lampe(p[4], p[0], Integer.parseInt(p[1]), Integer.parseInt(p[2]), Integer.parseInt(p[3])));
        }
        noms().forEach(this::groupe);
    }

    // ---------------------------------------------------------------- commandes

    /** Groupes désignés : un groupe, « parvis » (lampadaires, bassins, allée et arbres) ou « tout ». */
    private List<Groupe> groupes(CommandSender s, String c) {
        List<Groupe> l = new ArrayList<>();
        for (String n : noms()) if (c.equals("tout") || n.equalsIgnoreCase(c) || c.equals("parvis") && PARVIS.contains(n)) l.add(groupe(n));
        if (l.isEmpty()) s.sendMessage("§cAucun groupe « " + c + " ». Voir §e/facade liste");
        return l;
    }

    private List<Spot> cible(CommandSender s, String c) {
        List<Spot> l = new ArrayList<>();
        for (Spot x : spots.values())
            if (c.equalsIgnoreCase("tout") || x.nom.equalsIgnoreCase(c) || x.groupe.equalsIgnoreCase(c) || c.equalsIgnoreCase("parvis") && PARVIS.contains(x.groupe)) l.add(x);
        if (l.isEmpty()) s.sendMessage("§cAucun spot pour « " + c + " ». Voir §e/facade liste");
        return l;
    }

    /** auto, allumer ou eteindre [groupe] [secondes] */
    private void mode(CommandSender s, String[] a, String mode, String texte) {
        String c = "tout";
        Double duree = null;
        for (int i = 1; i < a.length; i++) {
            Double n = nombre(a[i]);
            if (n != null) duree = Math.max(0, Math.min(60, n));
            else c = a[i].toLowerCase(Locale.ROOT);
        }
        List<Groupe> l = groupes(s, c);
        World w = lieu();
        for (Groupe g : l) {
            g.mode = mode;
            // gardée seulement si l'état change maintenant : sinon elle servirait à la tombée de la nuit
            g.prochaineDuree = doitBriller(mode, w) != g.veut ? duree : null;
            getConfig().set("groupes." + g.nom + ".mode", mode);
        }
        if (l.isEmpty()) return;
        saveConfig();
        s.sendMessage("§a" + c + " : " + texte);
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        String sous = a.length == 0 ? "aide" : a[0].toLowerCase(Locale.ROOT);
        switch (sous) {
            case "auto" -> mode(s, a, "auto", "allumé la nuit.");
            case "allumer" -> mode(s, a, "on", "allumé, de jour comme de nuit. §7Retour à la normale : §e/facade auto");
            case "eteindre" -> mode(s, a, "off", "éteint. §7Pour le rendre à la nuit : §e/facade auto");
            case "hall" -> hall(s);
            case "ajouter" -> ajouter(s, a);
            case "viser" -> viser(s, a);
            case "fondu" -> {
                Double n = a.length >= 2 ? nombre(a[1]) : null;
                if (n == null) {
                    s.sendMessage("§c/facade fondu <secondes, de 0 à 60>");
                    return true;
                }
                getConfig().set("fondu", Math.max(0, Math.min(60, n)));
                saveConfig();
                s.sendMessage("§aFondu réglé.");
            }
            case "retirer" -> {
                if (a.length < 2) {
                    s.sendMessage("§c/facade retirer <nom|groupe|parvis|tout>");
                    return true;
                }
                String c = a[1].toLowerCase(Locale.ROOT);
                int n = 0;
                for (Spot x : cible(s, c)) {
                    x.retirer();
                    spots.remove(x.nom);
                    n++;
                }
                fond.removeIf(p -> c.equals("tout") || p.groupe().equalsIgnoreCase(c) || c.equals("parvis") && PARVIS.contains(p.groupe()));
                lampes.removeIf(p -> {
                    boolean oui = c.equals("tout") || p.groupe.equalsIgnoreCase(c) || c.equals("parvis") && PARVIS.contains(p.groupe);
                    if (oui) p.retirer();
                    return oui;
                });
                if (spots.isEmpty() && fond.isEmpty() && lampes.isEmpty()) lumieres.eteindre();
                sauver();
                s.sendMessage("§aRetiré (" + n + " spot(s)).");
            }
            case "couleur" -> {
                String c = a.length >= 3 ? a[2].toLowerCase(Locale.ROOT) : "";
                if (!COULEURS.containsKey(c)) {
                    s.sendMessage("§c/facade couleur <nom|groupe|parvis|tout> <" + String.join("|", COULEURS.keySet()) + ">");
                    return true;
                }
                for (Spot x : cible(s, a[1])) x.couleur = c;
                sauver();
            }
            case "longueur" -> {
                Double n = a.length >= 3 ? nombre(a[2]) : null;
                if (n == null) {
                    s.sendMessage("§c/facade longueur <nom|groupe|parvis|tout> <blocs, 0 = pas de faisceau>");
                    return true;
                }
                for (Spot x : cible(s, a[1])) {
                    x.longueur = Math.max(0, Math.min(30, n));
                    x.retirer();                    // reposé au prochain passage
                }
                sauver();
            }
            case "niveau" -> {
                Double n = a.length >= 3 ? nombre(a[2]) : null;
                if (n == null) {
                    s.sendMessage("§c/facade niveau <groupe|parvis|tout> <0-15>");
                    return true;
                }
                List<Groupe> l = groupes(s, a[1].toLowerCase(Locale.ROOT));
                for (Groupe g : l) {
                    g.niveau = (int) Math.max(0, Math.min(15, n));
                    getConfig().set("groupes." + g.nom + ".niveau", g.niveau);
                }
                if (l.isEmpty()) return true;
                saveConfig();
                s.sendMessage("§aNiveau réglé.");
            }
            case "liste" -> {
                for (String n : noms()) {
                    Groupe g = groupe(n);
                    long ns = spots.values().stream().filter(x -> x.groupe.equals(n)).count(), nl = lampes.stream().filter(x -> x.groupe.equals(n)).count(), np = fond.stream().filter(x -> x.groupe().equals(n)).count();
                    s.sendMessage("§e" + n + " §7: " + (g.veut ? "§aallumé" : "éteint") + "§7, mode " + g.mode + ", niveau " + g.niveau + " (" + ns + " spots, " + nl + " lampes, " + np + " lumières)");
                }
                s.sendMessage("§7Fondu : " + getConfig().getDouble("fondu", 3) + " s. « parvis » = " + String.join(", ", PARVIS));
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
        // enlève l'installation précédente du hall, toutes versions comprises
        List<String> siens = List.of("facade", "ciel", "coupole", "allee", "arbres");
        spots.values().removeIf(x -> {
            boolean vieux = siens.contains(x.groupe) && (x.nom.endsWith("_n") || x.nom.endsWith("_s"));
            if (vieux) x.retirer();
            return vieux;
        });
        for (Lampe l : lampes) l.retirer();
        lampes.clear();
        fond.clear();
        fond.addAll(Hall.fond(o));
        int points = fond.size();
        for (Spot x : Hall.spots(o)) spots.put(x.nom, x);
        List<Spot> dehors = Hall.parvis(o, fond);
        for (Spot x : dehors) spots.put(x.nom, x);
        lampes.addAll(Hall.lampes(o));
        noms().forEach(this::groupe);
        sauver();
        s.sendMessage("§aHall : " + Hall.spots(o).size() + " spots et " + points + " points de lumière. Parvis : " + dehors.size() + " spots et " + lampes.size() + " lampes.");
        s.sendMessage("§7Allumé la nuit. Pour voir tout de suite : §e/time set night §7ou §e/facade allumer");
    }

    private void ajouter(CommandSender s, String[] a) {
        if (!(s instanceof Player j) || a.length < 2) {
            s.sendMessage("§c/facade ajouter <nom> [groupe] §7(en jeu : le spot se pose à tes pieds et vise le bloc que tu regardes)");
            return;
        }
        Block b = j.getTargetBlockExact(120);
        if (b == null) {
            s.sendMessage("§cRegarde un bloc du mur à éclairer (120 blocs au maximum).");
            return;
        }
        Location l = j.getLocation();
        Spot x = new Spot();
        x.nom = a[1].replace('.', '_');
        x.groupe = a.length >= 3 ? a[2].toLowerCase(Locale.ROOT).replace('.', '_').replace(',', '_') : "facade";
        x.monde = l.getWorld().getName();
        x.x = l.getBlockX() + .5;
        x.y = l.getY();
        x.z = l.getBlockZ() + .5;
        x.but = b.getLocation().toCenterLocation().toVector();
        x.touche = 13;
        Spot vieux = spots.put(x.nom, x);
        if (vieux != null) vieux.retirer();
        groupe(x.groupe);
        sauver();
        s.sendMessage("§aSpot « " + x.nom + " » posé. §7Pour changer sa visée : regarde un autre bloc, puis §e/facade viser " + x.nom);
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
        x.retirer();                                // reposé et réorienté au prochain passage
        sauver();
        s.sendMessage("§a« " + x.nom + " » vise maintenant ce bloc.");
    }

    private static void aide(CommandSender s) {
        s.sendMessage("§6WzFacade §7— éclairage du hall et de son parvis");
        s.sendMessage("§e/facade hall §7: installe tout (à faire devant l'entrée)");
        s.sendMessage("§e/facade allumer §7| §eeteindre §7| §eauto [groupe] [secondes] §7: allumé, éteint, ou la nuit seulement");
        s.sendMessage("§e/facade niveau <groupe> <0-15> §7| §efondu <secondes> §7| §eliste");
        s.sendMessage("§e/facade couleur <cible> <couleur> §7| §elongueur <cible> <blocs>");
        s.sendMessage("§e/facade ajouter <nom> [groupe] §7| §eviser <nom> §7| §eretirer <cible>");
        s.sendMessage("§7Groupes : facade, coupole, lampadaires, bassins, allee, arbres ; parvis = les quatre derniers ; tout");
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> c = new ArrayList<>();
        String p = a[0].toLowerCase(Locale.ROOT);
        if (a.length == 1) c.addAll(List.of("hall", "auto", "allumer", "eteindre", "niveau", "fondu", "couleur", "longueur", "ajouter", "viser", "retirer", "liste"));
        else if (a.length == 2 && List.of("auto", "allumer", "eteindre", "niveau", "couleur", "longueur", "retirer").contains(p)) {
            c.add("tout");
            c.add("parvis");
            c.addAll(noms());
            if (List.of("couleur", "longueur", "retirer").contains(p)) c.addAll(spots.keySet());
        } else if (a.length == 2 && p.equals("viser")) c.addAll(spots.keySet());
        else if (a.length == 3 && p.equals("couleur")) c.addAll(COULEURS.keySet());
        String d = a[a.length - 1].toLowerCase(Locale.ROOT);
        c.removeIf(x -> !x.toLowerCase(Locale.ROOT).startsWith(d));
        return c;
    }
}
