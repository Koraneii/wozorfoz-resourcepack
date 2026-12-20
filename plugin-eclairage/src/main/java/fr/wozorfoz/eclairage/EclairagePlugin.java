package fr.wozorfoz.eclairage;

import org.bukkit.Location;
import org.bukkit.Particle;
import org.bukkit.block.Block;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabExecutor;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Player;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import java.util.logging.Level;

public final class EclairagePlugin extends JavaPlugin implements TabExecutor {

    private final Map<String, Zone> zones = new LinkedHashMap<>();
    /** ambiance -> (zone -> niveau) */
    private final Map<String, Map<String, Integer>> ambiances = new LinkedHashMap<>();
    private final Map<UUID, Location[]> selections = new HashMap<>();
    private File fichier;
    private long tick;

    @Override
    public void onEnable() {
        fichier = new File(getDataFolder(), "eclairage.yml");
        charger();
        var c = getCommand("eclairage");
        if (c != null) {
            c.setExecutor(this);
            c.setTabCompleter(this);
        }
        // seulement pendant un fondu : une zone ne travaille que quand son niveau doit changer
        getServer().getScheduler().runTaskTimer(this, () -> {
            tick++;
            boolean fini = false;
            for (Zone z : zones.values()) {
                boolean avant = z.cible >= 0;
                z.tick(tick);
                if (avant && z.cible < 0) fini = true;
            }
            if (fini) sauver();
        }, 1L, 1L);
    }

    @Override
    public void onDisable() {
        // un fondu interrompu : on pose directement le niveau visé
        for (Zone z : zones.values()) {
            if (z.cible >= 0) z.appliquer(z.cible);
        }
        sauver();
    }

    // ---------------------------------------------------------------- sauvegarde

    private void charger() {
        zones.clear();
        ambiances.clear();
        if (!fichier.exists()) return;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(fichier);
        ConfigurationSection zs = y.getConfigurationSection("zones");
        if (zs != null) {
            for (String nom : zs.getKeys(false)) {
                ConfigurationSection s = zs.getConfigurationSection(nom);
                if (s == null) continue;
                zones.put(nom, new Zone(nom, s.getString("monde"), s.getInt("x1"), s.getInt("y1"), s.getInt("z1"),
                        s.getInt("x2"), s.getInt("y2"), s.getInt("z2"), s.getInt("espacement", 4), s.getInt("niveau")));
            }
        }
        ConfigurationSection as = y.getConfigurationSection("ambiances");
        if (as != null) {
            for (String nom : as.getKeys(false)) {
                ConfigurationSection s = as.getConfigurationSection(nom);
                if (s == null) continue;
                Map<String, Integer> m = new LinkedHashMap<>();
                for (String z : s.getKeys(false)) m.put(z, s.getInt(z));
                ambiances.put(nom, m);
            }
        }
    }

    private void sauver() {
        YamlConfiguration y = new YamlConfiguration();
        for (Zone z : zones.values()) {
            ConfigurationSection s = y.createSection("zones." + z.nom);
            s.set("monde", z.monde);
            s.set("x1", z.x1);
            s.set("y1", z.y1);
            s.set("z1", z.z1);
            s.set("x2", z.x2);
            s.set("y2", z.y2);
            s.set("z2", z.z2);
            s.set("espacement", z.espacement);
            s.set("niveau", z.cible >= 0 ? z.cible : z.niveau);
        }
        for (var e : ambiances.entrySet()) {
            ConfigurationSection s = y.createSection("ambiances." + e.getKey());
            e.getValue().forEach(s::set);
        }
        try {
            y.save(fichier);
        } catch (IOException ex) {
            getLogger().log(Level.WARNING, "Sauvegarde de eclairage.yml impossible", ex);
        }
    }

    // ---------------------------------------------------------------- commandes

    private static Integer entier(CommandSender s, String v, int min, int max) {
        try {
            int n = Integer.parseInt(v);
            if (n >= min && n <= max) return n;
        } catch (NumberFormatException ignored) {
        }
        s.sendMessage("§c« " + v + " » : nombre entre " + min + " et " + max + " attendu.");
        return null;
    }

    private List<Zone> cible(CommandSender s, String c) {
        List<Zone> l = new ArrayList<>();
        if (c.equalsIgnoreCase("tout")) l.addAll(zones.values());
        else if (zones.containsKey(c)) l.add(zones.get(c));
        if (l.isEmpty()) s.sendMessage("§cAucune zone « " + c + " ».");
        return l;
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (a.length == 0 || a[0].equalsIgnoreCase("aide")) {
            aide(s);
            return true;
        }
        switch (a[0].toLowerCase(Locale.ROOT)) {
            case "pos1", "pos2" -> {
                if (!(s instanceof Player j)) {
                    s.sendMessage("§cÀ faire en jeu.");
                    return true;
                }
                // la position du joueur (bloc de ses pieds) : on vole à la hauteur voulue pour les lumières
                Location l = j.getLocation().getBlock().getLocation();
                Location[] sel = selections.computeIfAbsent(j.getUniqueId(), k -> new Location[2]);
                sel[a[0].equalsIgnoreCase("pos1") ? 0 : 1] = l;
                s.sendMessage("§a" + a[0] + " : §f" + l.getBlockX() + " " + l.getBlockY() + " " + l.getBlockZ()
                        + " §7(ta position)");
            }
            case "zone" -> zone(s, a);
            case "niveau" -> {
                if (a.length < 3) {
                    s.sendMessage("§c/eclairage niveau <zone|tout> <0-15> [fondu_ticks]");
                    return true;
                }
                Integer n = entier(s, a[2], 0, 15);
                Integer f = a.length >= 4 ? entier(s, a[3], 0, 72000) : Integer.valueOf(0);
                if (n == null || f == null) return true;
                for (Zone z : cible(s, a[1])) z.fondu(n, f, tick);
                if (f == 0) sauver();
            }
            case "noir" -> {
                Integer f = a.length >= 2 ? entier(s, a[1], 0, 72000) : Integer.valueOf(0);
                if (f == null) return true;
                for (Zone z : zones.values()) z.fondu(0, f, tick);
                if (f == 0) sauver();
            }
            case "ambiance" -> ambiance(s, a);
            case "liste" -> liste(s);
            case "montrer" -> {
                if (!(s instanceof Player j) || a.length < 2) {
                    s.sendMessage("§c/eclairage montrer <zone> §7(en jeu)");
                    return true;
                }
                for (Zone z : cible(s, a[1])) {
                    for (Block b : z.points()) {
                        j.spawnParticle(Particle.END_ROD, b.getLocation().add(0.5, 0.5, 0.5), 3, 0.1, 0.1, 0.1, 0);
                    }
                }
            }
            default -> aide(s);
        }
        return true;
    }

    private void zone(CommandSender s, String[] a) {
        if (a.length < 3) {
            s.sendMessage("§c/eclairage zone creer <nom> [espacement] §7| §c/eclairage zone supprimer <nom>");
            return;
        }
        String nom = a[2];
        if (a[1].equalsIgnoreCase("creer")) {
            if (!(s instanceof Player j)) {
                s.sendMessage("§cÀ faire en jeu, après /eclairage pos1 et pos2.");
                return;
            }
            Location[] sel = selections.get(j.getUniqueId());
            if (sel == null || sel[0] == null || sel[1] == null || sel[0].getWorld() != sel[1].getWorld()) {
                s.sendMessage("§cIl faut d'abord §e/eclairage pos1 §cet §e/eclairage pos2 §c(dans le même monde).");
                return;
            }
            Integer esp = a.length >= 4 ? entier(s, a[3], 1, 16) : Integer.valueOf(4);
            if (esp == null) return;
            Zone ancienne = zones.remove(nom);
            if (ancienne != null) ancienne.appliquer(0);
            Zone z = new Zone(nom, sel[0].getWorld().getName(), sel[0].getBlockX(), sel[0].getBlockY(), sel[0].getBlockZ(),
                    sel[1].getBlockX(), sel[1].getBlockY(), sel[1].getBlockZ(), esp, 0);
            zones.put(nom, z);
            int utilisables = 0, total = 0;
            for (Block b : z.points()) {
                total++;
                var t = b.getType();
                if (t.isAir() || t == org.bukkit.Material.LIGHT) utilisables++;
            }
            sauver();
            s.sendMessage("§aZone « " + nom + " » créée : §f" + utilisables + "§a points de lumière sur §f" + total
                    + " §a(tous les " + esp + " blocs, à la hauteur y = " + z.y2 + "). "
                    + "§7Vérifie avec §e/eclairage montrer " + nom + "§7, puis §e/eclairage niveau " + nom + " 12");
            if (utilisables < total) {
                s.sendMessage("§7Les " + (total - utilisables) + " points occupés par un bloc sont ignorés (rien n'est remplacé).");
            }
        } else if (a[1].equalsIgnoreCase("supprimer")) {
            Zone z = zones.remove(nom);
            if (z == null) {
                s.sendMessage("§cAucune zone « " + nom + " ».");
                return;
            }
            z.appliquer(0);
            for (Map<String, Integer> m : ambiances.values()) m.remove(nom);
            sauver();
            s.sendMessage("§aZone « " + nom + " » supprimée et ses blocs de lumière retirés.");
        } else {
            s.sendMessage("§c/eclairage zone creer <nom> [espacement] §7| §c/eclairage zone supprimer <nom>");
        }
    }

    private void ambiance(CommandSender s, String[] a) {
        if (a.length < 2) {
            s.sendMessage("§c/eclairage ambiance <nom> [fondu_ticks] §7| §cenregistrer <nom> §7| §csupprimer <nom> §7| §cliste");
            return;
        }
        String sous = a[1].toLowerCase(Locale.ROOT);
        switch (sous) {
            case "enregistrer" -> {
                if (a.length < 3) {
                    s.sendMessage("§c/eclairage ambiance enregistrer <nom>");
                    return;
                }
                Map<String, Integer> m = new LinkedHashMap<>();
                for (Zone z : zones.values()) m.put(z.nom, z.cible >= 0 ? z.cible : z.niveau);
                ambiances.put(a[2], m);
                sauver();
                s.sendMessage("§aAmbiance « " + a[2] + " » enregistrée avec les niveaux actuels : §f" + m);
            }
            case "supprimer" -> {
                if (a.length < 3 || ambiances.remove(a[2]) == null) {
                    s.sendMessage("§cAmbiance inconnue.");
                    return;
                }
                sauver();
                s.sendMessage("§aAmbiance supprimée.");
            }
            case "liste" -> {
                s.sendMessage("§6Ambiances :");
                ambiances.forEach((n, m) -> s.sendMessage("§e" + n + " §7" + m));
            }
            default -> {
                Map<String, Integer> m = ambiances.get(a[1]);
                if (m == null) {
                    s.sendMessage("§cAmbiance « " + a[1] + " » inconnue. §7/eclairage ambiance liste");
                    return;
                }
                Integer f = a.length >= 3 ? entier(s, a[2], 0, 72000) : Integer.valueOf(0);
                if (f == null) return;
                m.forEach((zn, n) -> {
                    Zone z = zones.get(zn);
                    if (z != null) z.fondu(n, f, tick);
                });
                if (f == 0) sauver();
            }
        }
    }

    private void liste(CommandSender s) {
        s.sendMessage("§6Zones d'éclairage :");
        for (Zone z : zones.values()) {
            s.sendMessage("§e" + z.nom + " §7niveau §f" + z.niveau + (z.cible >= 0 ? " §7→ " + z.cible : "")
                    + " §7(" + z.x1 + " " + z.y2 + " " + z.z1 + " → " + z.x2 + " " + z.y2 + " " + z.z2
                    + ", tous les " + z.espacement + ")");
        }
        s.sendMessage("§6Ambiances : §f" + String.join(", ", ambiances.keySet()));
    }

    private void aide(CommandSender s) {
        s.sendMessage("§6WzÉclairage §7— éclairage réel par blocs de lumière invisibles");
        s.sendMessage("§e/eclairage pos1 §7| §epos2 §7: coins de la zone, à ta position ; les lumières vont à la hauteur la plus haute des deux");
        s.sendMessage("§e/eclairage zone creer <nom> [espacement] §7| §ezone supprimer <nom> §7| §emontrer <zone>");
        s.sendMessage("§e/eclairage niveau <zone|tout> <0-15> [fondu_ticks] §7| §enoir [fondu_ticks]");
        s.sendMessage("§e/eclairage ambiance enregistrer <nom> §7: retient les niveaux actuels de toutes les zones");
        s.sendMessage("§e/eclairage ambiance <nom> [fondu_ticks] §7| §eambiance liste §7| §eambiance supprimer <nom>");
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> c = new ArrayList<>();
        if (a.length == 1) {
            c.addAll(List.of("aide", "pos1", "pos2", "zone", "niveau", "noir", "ambiance", "liste", "montrer"));
        } else if (a.length == 2) {
            switch (a[0].toLowerCase(Locale.ROOT)) {
                case "zone" -> c.addAll(List.of("creer", "supprimer"));
                case "niveau" -> {
                    c.addAll(zones.keySet());
                    c.add("tout");
                }
                case "montrer" -> c.addAll(zones.keySet());
                case "ambiance" -> {
                    c.addAll(ambiances.keySet());
                    c.addAll(List.of("enregistrer", "supprimer", "liste"));
                }
                default -> { }
            }
        } else if (a.length == 3 && a[0].equalsIgnoreCase("zone") && a[1].equalsIgnoreCase("supprimer")) {
            c.addAll(zones.keySet());
        } else if (a.length == 3 && a[0].equalsIgnoreCase("ambiance") && a[1].equalsIgnoreCase("supprimer")) {
            c.addAll(ambiances.keySet());
        } else if (a.length == 3 && a[0].equalsIgnoreCase("niveau")) {
            c.addAll(List.of("0", "4", "8", "12", "15"));
        }
        String debut = a[a.length - 1].toLowerCase(Locale.ROOT);
        c.removeIf(x -> !x.toLowerCase(Locale.ROOT).startsWith(debut));
        return c;
    }
}
