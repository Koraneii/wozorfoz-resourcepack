package fr.wozorfoz.lasers;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabExecutor;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Entity;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeSet;
import java.util.logging.Level;

/** Lasers de scène : ne travaille que pour les lasers allumés, et seulement quand quelque chose bouge. */
public final class LasersPlugin extends JavaPlugin implements TabExecutor {

    static final Map<String, Integer> RVB = new LinkedHashMap<>();
    static {
        RVB.put("vert", 0x40FF40); RVB.put("rouge", 0xFF2020); RVB.put("bleu", 0x2848FF); RVB.put("cyan", 0x20E8FF);
        RVB.put("violet", 0x9A30FF); RVB.put("magenta", 0xFF30E0); RVB.put("rose", 0xFF3C96); RVB.put("orange", 0xFF8010);
        RVB.put("jaune", 0xFFE020); RVB.put("or", 0xF0BE28); RVB.put("blanc", 0xFFFFFF);
    }
    private static final List<String> FIGURES = List.of("eventail", "vague", "tunnel", "ciseaux", "balayage");

    private final Map<String, Laser> lasers = new LinkedHashMap<>();
    private File fichier;
    private long tick;

    int rayons() { return Math.max(1, Math.min(24, getConfig().getInt("rayons", 7))); }
    float longueur() { return (float) getConfig().getDouble("longueur", 48); }
    float largeur() { return (float) getConfig().getDouble("largeur", 0.08); }
    float portee() { return (float) getConfig().getDouble("portee-affichage", 3); }

    @Override
    public void onEnable() {
        saveDefaultConfig();
        fichier = new File(getDataFolder(), "lasers.yml");
        for (World w : Bukkit.getWorlds())
            for (Entity e : w.getEntitiesByClass(ItemDisplay.class)) if (e.getScoreboardTags().contains("wzla_rayon")) e.remove();
        charger();
        getLogger().info(lasers.size() + " laser(s) chargé(s).");
        var c = getCommand("laser");
        if (c != null) { c.setExecutor(this); c.setTabCompleter(this); }
        getServer().getScheduler().runTaskTimer(this, this::boucle, 1L, 1L);
    }

    @Override
    public void onDisable() {
        lasers.values().forEach(Laser::supprimer);
    }

    private void boucle() {
        tick++;
        int pas = Math.max(1, getConfig().getInt("pas", 4));
        for (Laser l : lasers.values()) {
            if (!l.allume) continue;
            // la figure vise la position du prochain pas : le mouvement est continu
            if (l.anime && (tick - l.debut) % pas == 0) l.orienter(this, tick - l.debut + pas, pas);
            if (l.chenillard > 0 || l.strobe > 0) l.afficher(tick, false);
        }
    }

    // ---------------------------------------------------------------- sauvegarde

    private void charger() {
        if (!fichier.exists()) return;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(fichier);
        for (String nom : y.getKeys(false)) {
            ConfigurationSection s = y.getConfigurationSection(nom);
            if (s == null) continue;
            Laser l = new Laser(nom, s.getBoolean("suspendu"));
            l.groupe = s.getString("groupe", "");
            l.monde = s.getString("monde", "world");
            l.x = s.getDouble("x"); l.y = s.getDouble("y"); l.z = s.getDouble("z");
            l.lacet = (float) s.getDouble("lacet");
            lasers.put(nom, l);
        }
    }

    private void sauver() {
        YamlConfiguration y = new YamlConfiguration();
        for (Laser l : lasers.values()) {
            ConfigurationSection s = y.createSection(l.nom);
            s.set("groupe", l.groupe);
            s.set("monde", l.monde);
            s.set("x", l.x); s.set("y", l.y); s.set("z", l.z);
            s.set("lacet", l.lacet);
            s.set("suspendu", l.suspendu);
        }
        try {
            y.save(fichier);
        } catch (IOException e) {
            getLogger().log(Level.WARNING, "Sauvegarde de lasers.yml impossible", e);
        }
    }

    // ---------------------------------------------------------------- pilotage

    private List<Laser> cible(CommandSender s, String c) {
        List<Laser> r = new ArrayList<>();
        for (Laser l : lasers.values())
            if (c.equalsIgnoreCase("tout") || l.nom.equalsIgnoreCase(c) || l.groupe.equalsIgnoreCase(c)) r.add(l);
        // « tout » sans laser enregistré n'est pas une erreur : les commandes d'arrêt l'utilisent
        if (r.isEmpty() && !c.equalsIgnoreCase("tout")) s.sendMessage("§cAucun laser pour « " + c + " ».");
        return r;
    }

    private void allumer(Laser l) {
        if (!l.allume) l.allumeLe = tick;
        l.allume = true;
        if (!l.creer(this)) return;
        l.orienter(this, l.anime ? tick - l.debut : 0, 0);
        l.afficher(tick, true);
    }

    private void figure(Laser l, String f, double ouverture, double amplitude, double periode, Double inclinaison, int ticks) {
        l.figure = f;
        l.ouverture = ouverture;
        l.amplitude = amplitude;
        l.periode = periode;
        if (inclinaison != null) l.inclinaison = inclinaison;
        l.anime = !f.equals("eventail");
        l.debut = tick;
        // tout juste rallumé : il apparaît en place au lieu de balayer la scène
        l.orienter(this, 0, !l.allume || l.allumeLe == tick ? 0 : ticks);
    }

    private static double nb(String[] a, int i, double def) {
        return a.length > i ? Double.parseDouble(a[i].replace(',', '.')) : def;
    }

    private void piloter(CommandSender s, String sous, String[] a) {
        List<Laser> c = cible(s, a[1]);
        if (c.isEmpty()) return;
        switch (sous) {
            case "allumer", "couleur" -> {
                Integer v = a.length > 2 ? RVB.get(a[2].toLowerCase(Locale.ROOT)) : null;
                if (v == null && (a.length > 2 || sous.equals("couleur"))) {
                    s.sendMessage("§cCouleurs : " + String.join(", ", RVB.keySet()));
                    return;
                }
                for (Laser l : c) {
                    if (v != null) l.rvb = v;
                    if (!sous.equals("allumer")) {
                        l.afficher(tick, true);
                        continue;
                    }
                    allumer(l);
                    if (!l.creer(this)) s.sendMessage("§eLaser « " + l.nom + " » : " + (Bukkit.getWorld(l.monde) == null
                            ? "monde « " + l.monde + " » introuvable." : "zone non chargée, rapproche-toi."));
                }
            }
            case "eteindre" -> {
                for (Laser l : c) {
                    l.allume = false;
                    l.chenillard = l.strobe = 0;
                    l.afficher(tick, false);
                }
            }
            case "eventail" -> { for (Laser l : c) figure(l, sous, nb(a, 2, 60), 0, 40, a.length > 3 ? nb(a, 3, 0) : null, (int) nb(a, 4, 10)); }
            case "vague" -> { for (Laser l : c) figure(l, sous, nb(a, 2, 80), nb(a, 3, 12), nb(a, 4, 40), a.length > 5 ? nb(a, 5, 0) : null, 4); }
            case "balayage" -> { for (Laser l : c) figure(l, sous, nb(a, 2, 30), nb(a, 3, 35), nb(a, 4, 60), a.length > 5 ? nb(a, 5, 0) : null, 4); }
            case "tunnel" -> { for (Laser l : c) figure(l, sous, nb(a, 2, 30), 0, nb(a, 3, 60), a.length > 4 ? nb(a, 4, 0) : null, 4); }
            case "ciseaux" -> { for (Laser l : c) figure(l, sous, nb(a, 2, 90), 0, nb(a, 3, 40), a.length > 4 ? nb(a, 4, 0) : null, 4); }
            case "chenillard" -> {
                for (Laser l : c) {
                    l.chenillard = Math.max(1, nb(a, 2, 4));
                    l.largeur = (int) Math.max(1, nb(a, 3, 2));
                    l.effetDebut = tick;
                    if (!l.allume) allumer(l);
                }
            }
            case "strobe" -> { for (Laser l : c) { l.strobe = Math.max(0, nb(a, 2, 6)); l.effetDebut = tick; l.afficher(tick, false); } }
            case "stop" -> { for (Laser l : c) { l.chenillard = l.strobe = 0; l.anime = false; l.afficher(tick, false); } }
            default -> aide(s);
        }
    }

    private void ajouter(CommandSender s, String[] a) {
        if (!(s instanceof Player j) || a.length < 2) {
            s.sendMessage("§c/laser ajouter <nom> [groupe] §7(en jeu, en visant un laser de wz_scene)");
            return;
        }
        Block b = j.getTargetBlockExact(32);
        Location v = b != null ? b.getLocation().add(0.5, 0.5, 0.5) : j.getEyeLocation();
        ItemDisplay choix = null;
        double meilleur = 9;
        boolean suspendu = false;
        for (Entity e : v.getWorld().getNearbyEntities(v, 2.5, 2.5, 2.5, en -> en instanceof ItemDisplay)) {
            var it = ((ItemDisplay) e).getItemStack();
            if (it == null || !it.hasItemMeta() || !it.getItemMeta().hasItemModel()) continue;
            String m = it.getItemMeta().getItemModel().getKey();
            if (!m.equals("laser") && !m.equals("laser_suspendu")) continue;
            double d = e.getLocation().distanceSquared(v);
            if (d < meilleur) { meilleur = d; choix = (ItemDisplay) e; suspendu = m.equals("laser_suspendu"); }
        }
        if (choix == null) {
            s.sendMessage("§cAucun laser près du bloc visé (posé avec /function wz_scene:objets).");
            return;
        }
        Laser vieux = lasers.remove(a[1]);
        if (vieux != null) vieux.supprimer();
        Laser l = new Laser(a[1], suspendu);
        l.groupe = a.length > 2 ? a[2] : "lasers";
        Location o = choix.getLocation();
        l.lacet = o.getYaw() + 180;
        double r = Math.toRadians(l.lacet);
        l.monde = o.getWorld().getName();
        l.x = o.getX() - Math.sin(r) * 0.3;                // fente à l'avant du boîtier
        l.z = o.getZ() + Math.cos(r) * 0.3;
        l.y = o.getY() + (suspendu ? 0.25 : -0.25);
        lasers.put(l.nom, l);
        sauver();
        s.sendMessage("§aLaser « " + l.nom + " » ajouté au groupe « " + l.groupe + " ». Essaie : §e/laser allumer " + l.nom + " vert");
    }

    private void sceneDeplacement(CommandSender s, String[] a) {
        Transfo t = Transfo.lire(a, 1);
        if (t == null) return;
        int n = 0;
        for (Laser l : lasers.values()) {
            if (!t.dans(l.monde, l.x, l.y, l.z)) continue;
            n++;
            l.allume = false;
            l.chenillard = l.strobe = 0;
            l.supprimer();
            if (a[0].equalsIgnoreCase("scene-preparer")) continue;
            double[] p = t.point(l.x, l.y, l.z);
            l.x = p[0]; l.y = p[1]; l.z = p[2];
            l.lacet = t.lacet(l.lacet);
        }
        if (a[0].equalsIgnoreCase("scene-deplacer")) sauver();
        s.sendMessage("§7WzLasers : " + n + " laser(s).");
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        String sous = a.length == 0 ? "aide" : a[0].toLowerCase(Locale.ROOT);
        try {
            switch (sous) {
                case "scene-preparer", "scene-deplacer" -> sceneDeplacement(s, a);
                case "ajouter" -> ajouter(s, a);
                case "retirer" -> {
                    Laser l = a.length > 1 ? lasers.remove(a[1]) : null;
                    if (l == null) { s.sendMessage("§c/laser retirer <nom>"); return true; }
                    l.supprimer();
                    sauver();
                    s.sendMessage("§aLaser retiré de la liste (l'objet reste en place).");
                }
                case "groupe" -> {
                    if (a.length < 3) { s.sendMessage("§c/laser groupe <cible> <groupe>"); return true; }
                    for (Laser l : cible(s, a[1])) l.groupe = a[2];
                    sauver();
                    s.sendMessage("§aGroupe mis à jour.");
                }
                case "liste" -> {
                    s.sendMessage("§6Lasers (" + lasers.size() + ") :");
                    for (Laser l : lasers.values()) s.sendMessage("§e" + l.nom + " §7" + l.groupe + (l.allume ? " §aallumé" : " §8éteint"));
                }
                case "reload" -> {
                    lasers.values().forEach(Laser::supprimer);
                    lasers.clear();
                    reloadConfig();
                    charger();
                    s.sendMessage("§aRéglages et lasers.yml relus : " + lasers.size() + " laser(s), éteint(s).");
                }
                case "aide" -> aide(s);
                default -> {
                    if (a.length < 2) aide(s);
                    else piloter(s, sous, a);
                }
            }
        } catch (NumberFormatException e) {
            s.sendMessage("§cNombre mal écrit : " + e.getMessage());
        }
        return true;
    }

    private void aide(CommandSender s) {
        s.sendMessage("§6WzLasers §7— cible = nom, groupe ou « tout »");
        s.sendMessage("§e/laser ajouter <nom> [groupe] §7(en visant) §8| §eretirer <nom> §8| §egroupe §8| §eliste §8| §ereload");
        s.sendMessage("§e/laser allumer <cible> [couleur] §8| §eeteindre <cible> §8| §ecouleur <cible> <couleur>");
        s.sendMessage("§e/laser eventail <cible> [ouverture] [inclinaison] [ticks]");
        s.sendMessage("§e/laser vague|balayage <cible> [ouverture] [amplitude] [ticks_par_cycle] [inclinaison]");
        s.sendMessage("§e/laser tunnel|ciseaux <cible> [ouverture] [ticks_par_cycle] [inclinaison]");
        s.sendMessage("§e/laser chenillard <cible> [ticks] [nb] §8| §estrobe <cible> [ticks] §8| §estop <cible>");
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> c = new ArrayList<>();
        if (a.length == 1) {
            c.addAll(List.of("ajouter", "retirer", "groupe", "liste", "allumer", "eteindre", "couleur", "chenillard", "strobe", "stop", "reload"));
            c.addAll(FIGURES);
        } else if (a.length == 2) {
            TreeSet<String> n = new TreeSet<>(lasers.keySet());
            for (Laser l : lasers.values()) n.add(l.groupe);
            n.add("tout");
            c.addAll(n);
        } else if (a.length == 3 && (a[0].equals("allumer") || a[0].equals("couleur"))) c.addAll(RVB.keySet());
        String d = a[a.length - 1].toLowerCase(Locale.ROOT);
        c.removeIf(x -> !x.toLowerCase(Locale.ROOT).startsWith(d));
        return c;
    }
}
