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
    private final List<Suivi> suivis = new ArrayList<>();
    private File fichier;
    private long tick;

    @Override
    public void onEnable() {
        fichier = new File(getDataFolder(), "eclairage.yml");
        charger();
        for (org.bukkit.World w : org.bukkit.Bukkit.getWorlds())
            for (var e : w.getEntitiesByClass(org.bukkit.entity.BlockDisplay.class))
                if (e.getScoreboardTags().contains("wze_faisceau")) e.remove();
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
            for (Suivi v : suivis) v.tick(tick);
        }, 1L, 1L);
    }

    @Override
    public void onDisable() {
        arreterSuivis(new ArrayList<>(zones.values()));
        // un fondu interrompu : on pose directement le niveau visé
        for (Zone z : zones.values()) {
            if (z.avantFlash >= 0 || z.cible >= 0) z.appliquer(z.niveauStable());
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
                Zone z = new Zone(nom, s.getString("monde"), s.getInt("x1"), s.getInt("y1"), s.getInt("z1"),
                        s.getInt("x2"), s.getInt("y2"), s.getInt("z2"), s.getInt("espacement", 4), s.getInt("niveau"));
                z.groupe = s.getString("groupe", "");
                String opt = s.getString("optique");
                if (opt != null && !opt.isEmpty()) z.optique = UUID.fromString(opt);
                if (s.isList("points")) {
                    z.pointsPerso = new ArrayList<>();
                    for (String p : s.getStringList("points")) {
                        String[] c = p.split(",");
                        z.pointsPerso.add(new int[]{Integer.parseInt(c[0]), Integer.parseInt(c[1]), Integer.parseInt(c[2])});
                    }
                }
                zones.put(nom, z);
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
            s.set("niveau", z.niveauStable());
            if (!z.groupe.isEmpty()) s.set("groupe", z.groupe);
            if (z.optique != null) s.set("optique", z.optique.toString());
            if (z.pointsPerso != null) {
                List<String> pts = new ArrayList<>();
                for (int[] p : z.pointsPerso) pts.add(p[0] + "," + p[1] + "," + p[2]);
                s.set("points", pts);
            }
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
        else for (Zone z : zones.values()) if (z.groupe.equalsIgnoreCase(c)) l.add(z);
        if (l.isEmpty()) s.sendMessage("§cAucune zone, projecteur ou groupe « " + c + " ».");
        return l;
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        if (a.length == 0 || a[0].equalsIgnoreCase("aide")) {
            aide(s);
            return true;
        }
        if (a[0].equalsIgnoreCase("scene-preparer") || a[0].equalsIgnoreCase("scene-deplacer")) {
            sceneDeplacement(s, a);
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
            case "flash" -> {
                if (a.length < 2) {
                    s.sendMessage("§c/eclairage flash <projecteur|zone|groupe|tout> [durée_ticks] [niveau] [descente_ticks]");
                    return true;
                }
                Integer d = a.length >= 3 ? entier(s, a[2], 1, 200) : Integer.valueOf(3);
                Integer n = a.length >= 4 ? entier(s, a[3], 0, 15) : Integer.valueOf(15);
                Integer r = a.length >= 5 ? entier(s, a[4], 0, 200) : Integer.valueOf(8);
                if (d == null || n == null || r == null) return true;
                for (Zone z : cible(s, a[1])) z.flash(n, d, r, tick);
            }
            case "noir" -> {
                Integer f = a.length >= 2 ? entier(s, a[1], 0, 72000) : Integer.valueOf(0);
                if (f == null) return true;
                for (Zone z : zones.values()) z.fondu(0, f, tick);
                if (f == 0) sauver();
            }
            case "ambiance" -> ambiance(s, a);
            case "projecteur" -> projecteur(s, a);
            case "groupe" -> {
                if (a.length < 3) {
                    s.sendMessage("§c/eclairage groupe <zone|projecteur> <groupe> §7(« - » pour aucun)");
                    return true;
                }
                for (Zone z : cible(s, a[1])) z.groupe = a[2].equals("-") ? "" : a[2];
                sauver();
                s.sendMessage("§aGroupe mis à jour.");
            }
            case "liste" -> liste(s);
            case "suivre" -> suivre(s, a);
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

    /** Projecteur en attente de sa tache au sol, par joueur. */
    private final Map<UUID, Zone> enAttente = new HashMap<>();

    private void projecteur(CommandSender s, String[] a) {
        if (!(s instanceof Player j) || a.length < 2) {
            s.sendMessage("§c/eclairage projecteur ajouter <nom> [rayon] [groupe] §7puis §c/eclairage projecteur sol");
            return;
        }
        switch (a[1].toLowerCase(Locale.ROOT)) {
            case "ajouter" -> {
                if (a.length < 3) {
                    s.sendMessage("§c/eclairage projecteur ajouter <nom> [rayon] [groupe] §7(en visant le projecteur)");
                    return;
                }
                Integer r = a.length >= 4 ? entier(s, a[3], 1, 8) : Integer.valueOf(3);
                if (r == null) return;
                Block b = j.getTargetBlockExact(32);
                Location visee = b != null ? b.getLocation().add(0.5, 0.5, 0.5) : j.getEyeLocation();
                org.bukkit.entity.Entity choix = null;
                double meilleur = 9;
                for (var e : visee.getWorld().getNearbyEntities(visee, 2.5, 2.5, 2.5,
                        en -> en.getScoreboardTags().contains("wz_sc_optique"))) {
                    double d = e.getLocation().distanceSquared(visee);
                    if (d < meilleur && !optiquePrise(e.getUniqueId(), a[2])) {
                        meilleur = d;
                        choix = e;
                    }
                }
                if (choix == null) {
                    s.sendMessage("§cAucun projecteur d'éclairage libre près du bloc visé (wash, découpe, blinder, poursuite de wz_scene).");
                    return;
                }
                Location o = choix.getLocation();
                Zone z = new Zone(a[2], o.getWorld().getName(), o.getBlockX(), o.getBlockY(), o.getBlockZ(),
                        o.getBlockX(), o.getBlockY(), o.getBlockZ(), r, 0);
                z.optique = choix.getUniqueId();
                z.pointsPerso = new ArrayList<>();
                if (a.length >= 5) z.groupe = a[4];
                Zone ancienne = zones.put(z.nom, z);
                if (ancienne != null) {
                    arreterSuivis(List.of(ancienne));
                    ancienne.appliquer(0);
                }
                enAttente.put(j.getUniqueId(), z);
                sauver();
                s.sendMessage("§aProjecteur « " + z.nom + " » trouvé. §eVise maintenant le sol qu'il doit éclairer §aet tape §e/eclairage projecteur sol");
            }
            case "supprimer" -> {
                Zone z = a.length >= 3 ? zones.get(a[2]) : null;
                if (z == null || !z.estProjecteur()) {
                    s.sendMessage("§c/eclairage projecteur supprimer <nom>");
                    return;
                }
                arreterSuivis(List.of(z));
                zones.remove(z.nom);
                z.appliquer(0);
                for (Map<String, Integer> m : ambiances.values()) m.remove(z.nom);
                sauver();
                s.sendMessage("§aProjecteur « " + z.nom + " » supprimé et sa lumière retirée (l'objet reste posé).");
            }
            case "rayon" -> {
                Zone z = a.length >= 4 ? zones.get(a[2]) : null;
                Integer r = a.length >= 4 ? entier(s, a[3], 1, 8) : null;
                if (z == null || !z.estProjecteur() || r == null) {
                    s.sendMessage("§c/eclairage projecteur rayon <nom> <1-8>");
                    return;
                }
                if (z.pointsPerso == null || z.pointsPerso.isEmpty()) {
                    z.espacement = r;
                    sauver();
                    s.sendMessage("§aRayon noté ; vise le sol et tape §e/eclairage projecteur sol " + z.nom);
                    return;
                }
                int minX = Integer.MAX_VALUE, maxX = Integer.MIN_VALUE, minZ = Integer.MAX_VALUE, maxZ = Integer.MIN_VALUE, cy = z.pointsPerso.get(0)[1];
                for (int[] q : z.pointsPerso) {
                    minX = Math.min(minX, q[0]); maxX = Math.max(maxX, q[0]);
                    minZ = Math.min(minZ, q[2]); maxZ = Math.max(maxZ, q[2]);
                }
                int cx = (minX + maxX) / 2, cz = (minZ + maxZ) / 2, niveau = z.niveauStable();
                z.appliquer(0);
                z.espacement = r;
                z.pointsPerso = new ArrayList<>();
                for (int dx = -r; dx <= r; dx += 2)
                    for (int dz = -r; dz <= r; dz += 2)
                        if (dx * dx + dz * dz <= r * r) z.pointsPerso.add(new int[]{cx + dx, cy, cz + dz});
                z.appliquer(niveau);
                sauver();
                s.sendMessage("§aRayon de « " + z.nom + " » passé à " + r + ".");
            }
            case "sol" -> {
                Zone z = a.length >= 3 ? zones.get(a[2]) : enAttente.get(j.getUniqueId());
                if (z == null || !z.estProjecteur()) {
                    s.sendMessage(a.length >= 3 ? "§cAucun projecteur « " + a[2] + " »." : "§cAucun projecteur en attente. §7Précise son nom : §e/eclairage projecteur sol <nom>");
                    return;
                }
                // le rayon traverse le verre, les vitres, les barreaux, les barrières et les lumières : on vise le vrai sol
                var touche = j.getWorld().rayTraceBlocks(j.getEyeLocation(), j.getEyeLocation().getDirection(), 96,
                        org.bukkit.FluidCollisionMode.NEVER, true, b -> {
                            String m = b.getType().name();
                            return !(m.contains("GLASS") || m.equals("IRON_BARS") || m.equals("BARRIER") || m.equals("LIGHT")
                                    || m.equals("TRIPWIRE") || m.endsWith("CHAIN"));
                        });
                Block sol = touche == null ? null : touche.getHitBlock();
                if (sol == null) {
                    s.sendMessage("§cVise un bloc du sol (96 blocs au plus).");
                    return;
                }
                arreterSuivis(List.of(z));
                int niveau = z.niveau;
                z.appliquer(0);
                // tache ronde : un point tous les 2 blocs dans le rayon, juste au-dessus du sol visé
                int r = z.espacement;
                z.pointsPerso = new ArrayList<>();
                int cx = sol.getX(), cy = sol.getY() + 1, cz = sol.getZ();
                for (int dx = -r; dx <= r; dx += 2) {
                    for (int dz = -r; dz <= r; dz += 2) {
                        if (dx * dx + dz * dz <= r * r) z.pointsPerso.add(new int[]{cx + dx, cy, cz + dz});
                    }
                }
                enAttente.remove(j.getUniqueId());
                z.appliquer(niveau);
                sauver();
                s.sendMessage("§aTache de lumière de « " + z.nom + " » : §f" + z.pointsPerso.size() + " §apoints autour de "
                        + cx + " " + cy + " " + cz + " §7(bloc visé : " + sol.getType().name().toLowerCase(Locale.ROOT) + "). §7Essaie §e/eclairage niveau " + z.nom + " 14 20");
            }
            default -> s.sendMessage("§c/eclairage projecteur ajouter <nom> [rayon] [groupe] §7| §cprojecteur sol [nom]");
        }
    }

    /** L'optique est-elle déjà utilisée par un autre projecteur que `sauf` ? */
    private boolean optiquePrise(UUID id, String sauf) {
        for (Zone z : zones.values()) if (id.equals(z.optique) && !z.nom.equals(sauf)) return true;
        return false;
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

    // ---------------------------------------------------------------- poursuites

    /** Libère ces projecteurs : un suivi s'arrête en entier dès qu'un de ses projecteurs est repris. */
    private void arreterSuivis(List<Zone> l) {
        suivis.removeIf(v -> {
            if (java.util.Collections.disjoint(v.zones, l)) return false;
            v.arreter();
            return true;
        });
    }

    private void suivre(CommandSender s, String[] a) {
        if (a.length < 3) {
            s.sendMessage("§c/eclairage suivre <poursuite|groupe> <joueur|stop>");
            return;
        }
        List<Zone> l = cible(s, a[1]);
        l.removeIf(z -> !z.estProjecteur() || !(org.bukkit.Bukkit.getEntity(z.optique) instanceof org.bukkit.entity.ItemDisplay d)
                || !d.getScoreboardTags().contains("wz_sc_poursuite"));
        if (a[2].equalsIgnoreCase("stop")) {
            arreterSuivis(l);
            s.sendMessage("§aLes poursuites reviennent à leur tache fixe.");
            return;
        }
        if (l.isEmpty()) {
            s.sendMessage("§cAucune poursuite sur trépied dans « " + a[1] + " » (ou elle n'est pas chargée).");
            return;
        }
        Player p = org.bukkit.Bukkit.getPlayerExact(a[2]);
        if (p == null) {
            s.sendMessage("§cJoueur « " + a[2] + " » introuvable.");
            return;
        }
        arreterSuivis(l);
        for (Zone z : l) {
            int n = z.niveauStable();
            z.cible = -1;
            z.avantFlash = -1;
            z.appliquer(0);          // retire la tache fixe avant de suivre
            z.suivi = true;
            z.appliquer(n);
            if (n == 0) z.fondu(13, 15, tick);
        }
        suivis.add(new Suivi(p, l));
        s.sendMessage("§a" + l.size() + " poursuite(s) sur " + p.getName() + ". §7Intensité : §e/eclairage niveau " + a[1] + " <0-15> [ticks]");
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
                for (Zone z : zones.values()) m.put(z.nom, z.niveauStable());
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

    // ---------------------------------------------------------------- déplacement de la scène (WzScene)

    private final Map<String, Integer> niveauxAvant = new LinkedHashMap<>();

    /**
     * Appelé par WzScene. « scene-preparer » retire les blocs de lumière des zones de la région (pour que
     * WorldEdit ne les copie pas) en retenant leur niveau ; « scene-deplacer » recale les zones et les rallume.
     */
    private void sceneDeplacement(CommandSender s, String[] a) {
        arreterSuivis(new ArrayList<>(zones.values()));
        Transfo t = Transfo.lire(a, 1);
        if (t == null) {
            s.sendMessage("§cArguments de déplacement invalides.");
            return;
        }
        if (a[0].equalsIgnoreCase("scene-preparer")) {
            niveauxAvant.clear();
            for (Zone z : zones.values()) {
                if (!t.dansBloc(z.monde, Math.floorDiv(z.x1 + z.x2, 2), Math.floorDiv(z.y1 + z.y2, 2), Math.floorDiv(z.z1 + z.z2, 2))) continue;
                niveauxAvant.put(z.nom, z.niveauStable());
                z.cible = -1;
                z.avantFlash = -1;
                z.appliquer(0);
            }
            s.sendMessage("§7WzEclairage : " + niveauxAvant.size() + " zone(s) éteinte(s) avant le déplacement.");
            return;
        }
        int n = 0;
        for (var en : niveauxAvant.entrySet()) {
            Zone z = zones.get(en.getKey());
            if (z == null) continue;
            int[] c1 = t.bloc(z.x1, z.y1, z.z1), c2 = t.bloc(z.x2, z.y2, z.z2);
            Zone nz = new Zone(z.nom, z.monde, c1[0], c1[1], c1[2], c2[0], c2[1], c2[2], z.espacement, 0);
            nz.groupe = z.groupe;
            nz.optique = z.optique;
            if (z.pointsPerso != null) {
                nz.pointsPerso = new ArrayList<>();
                for (int[] p : z.pointsPerso) nz.pointsPerso.add(t.bloc(p[0], p[1], p[2]));
            }
            zones.put(z.nom, nz);
            nz.appliquer(en.getValue());
            n++;
        }
        niveauxAvant.clear();
        sauver();
        s.sendMessage("§7WzEclairage : " + n + " zone(s) recalée(s) et rallumée(s).");
    }

    private void liste(CommandSender s) {
        s.sendMessage("§6Zones d'éclairage :");
        for (Zone z : zones.values()) {
            String quoi = z.estProjecteur()
                    ? "projecteur, " + (z.pointsPerso == null || z.pointsPerso.isEmpty() ? "§csol non choisi§7" : z.pointsPerso.size() + " points au sol")
                    : z.x1 + " " + z.y2 + " " + z.z1 + " → " + z.x2 + " " + z.y2 + " " + z.z2 + ", tous les " + z.espacement;
            s.sendMessage("§e" + z.nom + (z.groupe.isEmpty() ? "" : " §7[" + z.groupe + "]") + " §7niveau §f" + z.niveau
                    + (z.cible >= 0 ? " §7→ " + z.cible : "") + " §7(" + quoi + ")");
        }
        s.sendMessage("§6Ambiances : §f" + String.join(", ", ambiances.keySet()));
    }

    private void aide(CommandSender s) {
        s.sendMessage("§6WzÉclairage §7— éclairage réel par blocs de lumière invisibles");
        s.sendMessage("§e/eclairage pos1 §7| §epos2 §7: coins de la zone, à ta position ; les lumières vont à la hauteur la plus haute des deux");
        s.sendMessage("§e/eclairage zone creer <nom> [espacement] §7| §ezone supprimer <nom> §7| §emontrer <zone>");
        s.sendMessage("§e/eclairage projecteur ajouter <nom> [rayon] [groupe] §7(en visant le projecteur) puis §eprojecteur sol §7(en visant le sol)");
        s.sendMessage("§e/eclairage projecteur sol <nom> §7| §eprojecteur rayon <nom> <1-8> §7| §eprojecteur supprimer <nom>");
        s.sendMessage("§e/eclairage suivre <poursuite|groupe> <joueur|stop> §7: la poursuite accompagne un joueur, avec un faisceau léger");
        s.sendMessage("§e/eclairage niveau <zone|projecteur|groupe|tout> <0-15> [fondu_ticks] §7| §enoir [fondu_ticks] §7| §egroupe <nom> <groupe>");
        s.sendMessage("§e/eclairage flash <cible> [durée_ticks] [niveau] [descente_ticks] §7: coup de lumière (par défaut 3 ticks à 15, retour en 8 ticks)");
        s.sendMessage("§e/eclairage ambiance enregistrer <nom> §7: retient les niveaux actuels de toutes les zones");
        s.sendMessage("§e/eclairage ambiance <nom> [fondu_ticks] §7| §eambiance liste §7| §eambiance supprimer <nom>");
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> c = new ArrayList<>();
        if (a.length == 1) {
            c.addAll(List.of("aide", "pos1", "pos2", "zone", "projecteur", "groupe", "niveau", "flash", "noir", "ambiance", "suivre", "liste", "montrer"));
        } else if (a.length == 2) {
            switch (a[0].toLowerCase(Locale.ROOT)) {
                case "zone" -> c.addAll(List.of("creer", "supprimer"));
                case "projecteur" -> c.addAll(List.of("ajouter", "sol", "rayon", "supprimer"));
                case "groupe" -> c.addAll(zones.keySet());
                case "niveau", "flash", "suivre" -> {
                    c.addAll(zones.keySet());
                    for (Zone z : zones.values()) if (!z.groupe.isEmpty() && !c.contains(z.groupe)) c.add(z.groupe);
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
        } else if (a.length == 3 && a[0].equalsIgnoreCase("suivre")) {
            c.add("stop");
            for (Player p : org.bukkit.Bukkit.getOnlinePlayers()) c.add(p.getName());
        } else if (a.length == 3 && a[0].equalsIgnoreCase("niveau")) {
            c.addAll(List.of("0", "4", "8", "12", "15"));
        }
        String debut = a[a.length - 1].toLowerCase(Locale.ROOT);
        c.removeIf(x -> !x.toLowerCase(Locale.ROOT).startsWith(debut));
        return c;
    }
}
