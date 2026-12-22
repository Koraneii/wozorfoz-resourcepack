package fr.wozorfoz.lumieres;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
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
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.plugin.java.JavaPlugin;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.Set;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeSet;
import java.util.UUID;
import java.util.logging.Level;

public final class LumieresPlugin extends JavaPlugin implements TabExecutor {

    static final Map<String, Material> COULEURS = new LinkedHashMap<>();

    static {
        COULEURS.put("blanc", Material.WHITE_STAINED_GLASS);
        COULEURS.put("rouge", Material.RED_STAINED_GLASS);
        COULEURS.put("orange", Material.ORANGE_STAINED_GLASS);
        COULEURS.put("jaune", Material.YELLOW_STAINED_GLASS);
        COULEURS.put("vert", Material.LIME_STAINED_GLASS);
        COULEURS.put("vert_fonce", Material.GREEN_STAINED_GLASS);
        COULEURS.put("cyan", Material.CYAN_STAINED_GLASS);
        COULEURS.put("bleu_clair", Material.LIGHT_BLUE_STAINED_GLASS);
        COULEURS.put("bleu", Material.BLUE_STAINED_GLASS);
        COULEURS.put("violet", Material.PURPLE_STAINED_GLASS);
        COULEURS.put("magenta", Material.MAGENTA_STAINED_GLASS);
        COULEURS.put("rose", Material.PINK_STAINED_GLASS);
    }

    private final Map<String, Projecteur> projecteurs = new LinkedHashMap<>();

    /** Effet qui concerne plusieurs projecteurs à la fois (chenillard, arc-en-ciel, alternance). */
    private static final class Effet {
        String type;
        List<Projecteur> membres;
        double pas;        // ticks entre deux étapes (décimales permises : l'effet reste calé sur le tempo)
        long debut;        // tick de la première étape
        long prochain;
        int etape;
        int largeur = 1;   // chenillard : pas allumés en même temps
        int[] rangs;       // chenillard : étape à laquelle s'allume chaque membre
        int nbRangs;
        boolean rebond;    // chenillard : aller-retour
        int decalage;      // arc-en-ciel : écart de couleur entre voisins
        Material c1, c2;   // alternance
    }

    private final List<Effet> effets = new ArrayList<>();
    static final List<Material> ARC = List.of(Material.RED_STAINED_GLASS, Material.ORANGE_STAINED_GLASS,
            Material.YELLOW_STAINED_GLASS, Material.LIME_STAINED_GLASS, Material.CYAN_STAINED_GLASS,
            Material.BLUE_STAINED_GLASS, Material.PURPLE_STAINED_GLASS, Material.MAGENTA_STAINED_GLASS);
    private File fichier;
    private File fichierScene;
    /** Repère de la scène : centre et lacet du regard vers le public (null tant que /lumiere scene n'a pas servi). */
    private Location sceneCentre;
    private float sceneLacet;
    private long tick;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        fichier = new File(getDataFolder(), "lumieres.yml");
        fichierScene = new File(getDataFolder(), "scene.yml");
        charger();
        chargerScene();
        for (Projecteur p : projecteurs.values()) p.plugin = this;
        var c = getCommand("lumiere");
        if (c != null) {
            c.setExecutor(this);
            c.setTabCompleter(this);
        }
        getServer().getScheduler().runTaskTimer(this, this::boucle, 1L, 1L);
        // anciens faisceaux restés dans le monde (arrêt brutal)
        getServer().getScheduler().runTask(this, () -> {
            for (World w : Bukkit.getWorlds()) {
                for (Entity e : w.getEntities()) if (e.getScoreboardTags().contains("wzl_faisceau")) e.remove();
            }
        });
    }

    @Override
    public void onDisable() {
        for (Projecteur p : projecteurs.values()) {
            var b = p.entiteFaisceau();
            if (b != null) b.remove();
        }
    }

    float largeur(Projecteur.Type t) {
        return (float) getConfig().getDouble(t == Projecteur.Type.LYRE ? "lyre.largeur" : "par.largeur", 0.3);
    }

    float longueur(Projecteur.Type t) {
        return (float) getConfig().getDouble(t == Projecteur.Type.LYRE ? "lyre.longueur" : "par.longueur", 24);
    }

    boolean faisceauxFondus() {
        return !getConfig().getString("faisceaux", "fondu").equalsIgnoreCase("verre");
    }

    float porteeAffichage() {
        return (float) getConfig().getDouble("portee-affichage", 3.0);
    }

    // ---------------------------------------------------------------- boucle

    /** Ne travaille que pour les effets en cours, et seulement aux ticks où quelque chose change. */
    private void boucle() {
        tick++;
        for (Projecteur p : projecteurs.values()) {
            if (!p.allume) continue;
            Projecteur.Balayage b = p.balayage;
            if (b != null && tick >= b.prochain) {
                p.orienter(b.versB ? b.panB : b.panA, b.elevation, b.demi);
                b.versB = !b.versB;
                b.prochain = tick + b.demi;
            }
            if (p.strobe > 0 && tick >= p.prochainStrobe) {
                p.visible = !p.visible;
                p.appliquerVisibilite(this);
                p.prochainStrobe = tick + Math.max(1, p.strobe / 2);
            }
        }
        for (Effet e : effets) {
            if (tick < e.prochain) continue;
            // recalculé depuis le départ : les arrondis ne s'accumulent pas
            e.prochain = Math.max(tick + 1, e.debut + Math.round((e.etape + 1) * e.pas));
            int n = e.membres.size();
            for (int i = 0; i < n; i++) {
                Projecteur p = e.membres.get(i);
                if (!p.allume) continue;
                switch (e.type) {
                    case "chenillard" -> {
                        // une fenêtre de `largeur` rangs allumés avance d'un rang par étape
                        int r = e.rangs[i], m = e.nbRangs;
                        boolean dedans;
                        if (e.rebond) {
                            int course = Math.max(0, m - e.largeur);
                            int x = course == 0 ? 0 : e.etape % (2 * course);
                            int pos = x <= course ? x : 2 * course - x;
                            dedans = r >= pos && r < pos + e.largeur;
                        } else {
                            dedans = Math.floorMod(r - e.etape, m) < e.largeur;
                        }
                        if (p.visible != dedans) {
                            p.visible = dedans;
                            p.appliquerVisibilite(this);
                        }
                    }
                    case "arcenciel" -> p.changerCouleur(ARC.get(Math.floorMod(e.etape + i * e.decalage, ARC.size())));
                    case "alterner" -> p.changerCouleur(((i + e.etape) % 2 == 0) ? e.c1 : e.c2);
                    case "remplir" -> {
                        // s'allument un à un, dans l'ordre, et restent allumés
                        boolean dedans = i <= e.etape;
                        if (p.visible != dedans) {
                            p.visible = dedans;
                            p.appliquerVisibilite(this);
                        }
                    }
                    default -> { }
                }
            }
            e.etape++;
        }
        effets.removeIf(e -> e.type.equals("remplir") && e.etape >= e.membres.size());
        for (Projecteur p : projecteurs.values()) {
            if (p.finFlash > 0 && tick >= p.finFlash) {
                p.finFlash = 0;
                if (p.allume && p.visible) p.afficherTemporaire(p.couleur);
            }
        }
        // faisceaux perdus (tronçon de monde déchargé puis rechargé) : une vérification toutes les 2 s
        if (tick % 40 == 0) {
            for (Projecteur p : projecteurs.values()) {
                if (p.allume && p.type != Projecteur.Type.NEON && p.entiteFaisceau() == null && p.entiteTete() != null) {
                    p.faisceau = null;
                    p.allumer(this);
                    p.orienter(p.pan, p.elevation, 0);
                }
            }
        }
    }

    // ---------------------------------------------------------------- sauvegarde

    private void charger() {
        projecteurs.clear();
        if (!fichier.exists()) return;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(fichier);
        for (String nom : y.getKeys(false)) {
            ConfigurationSection s = y.getConfigurationSection(nom);
            if (s == null) continue;
            try {
                String socle = s.getString("socle");
                Projecteur p = new Projecteur(nom, s.getString("groupe", ""), Projecteur.Type.valueOf(s.getString("type")),
                        s.getString("monde"), UUID.fromString(s.getString("tete")),
                        socle == null || socle.isEmpty() ? null : UUID.fromString(socle),
                        (float) s.getDouble("repos"), (float) s.getDouble("lacet-base"));
                p.plugin = this;
                p.longueur = (float) s.getDouble("longueur", 0);
                if (p.type == Projecteur.Type.PAR) {
                    p.pan = (float) s.getDouble("pan", 0);
                    p.elevation = (float) s.getDouble("inclinaison", p.repos);
                }
                projecteurs.put(nom, p);
            } catch (RuntimeException ex) {
                getLogger().warning("Projecteur « " + nom + " » illisible dans lumieres.yml : " + ex.getMessage());
            }
        }
    }

    private void sauver() {
        YamlConfiguration y = new YamlConfiguration();
        for (Projecteur p : projecteurs.values()) {
            ConfigurationSection s = y.createSection(p.nom);
            s.set("groupe", p.groupe);
            s.set("type", p.type.name());
            s.set("monde", p.monde);
            s.set("tete", p.tete.toString());
            s.set("socle", p.socle == null ? "" : p.socle.toString());
            s.set("repos", p.repos);
            s.set("lacet-base", p.lacetBase);
            if (p.longueur > 0) s.set("longueur", p.longueur);
            if (p.type == Projecteur.Type.PAR && (p.pan != 0 || p.elevation != p.repos)) {
                s.set("pan", p.pan);
                s.set("inclinaison", p.elevation);
            }
        }
        try {
            y.save(fichier);
        } catch (IOException e) {
            getLogger().log(Level.WARNING, "Sauvegarde de lumieres.yml impossible", e);
        }
    }

    private void chargerScene() {
        if (!fichierScene.exists()) return;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(fichierScene);
        World w = Bukkit.getWorld(y.getString("monde", ""));
        if (w == null) return;
        sceneCentre = new Location(w, y.getDouble("x"), y.getDouble("y"), y.getDouble("z"));
        sceneLacet = (float) y.getDouble("lacet");
    }

    private void sauverScene() {
        YamlConfiguration y = new YamlConfiguration();
        y.set("monde", sceneCentre.getWorld().getName());
        y.set("x", sceneCentre.getX());
        y.set("y", sceneCentre.getY());
        y.set("z", sceneCentre.getZ());
        y.set("lacet", sceneLacet);
        try {
            y.save(fichierScene);
        } catch (IOException e) {
            getLogger().log(Level.WARNING, "Sauvegarde de scene.yml impossible", e);
        }
    }

    /**
     * Côté du projecteur vu du public : +1 à droite, -1 à gauche, 0 au centre (ou sans repère de scène).
     * La droite du public, qui regarde la scène, est à lacet (scène + 180) + 90.
     */
    private int cote(Projecteur p) {
        if (sceneCentre == null) return 0;
        Location o = p.origine();
        if (o == null || o.getWorld() != sceneCentre.getWorld()) return 0;
        double a = Math.toRadians(sceneLacet + 270);
        double dx = o.getX() - sceneCentre.getX(), dz = o.getZ() - sceneCentre.getZ();
        double d = dx * -Math.sin(a) + dz * Math.cos(a);
        return d > 0.5 ? 1 : d < -0.5 ? -1 : 0;
    }

    /** Profondeur vue du public : +1 à l'avant (côté public), -1 à l'arrière, 0 au milieu. */
    private int profondeur(Projecteur p) {
        if (sceneCentre == null) return 0;
        Location o = p.origine();
        if (o == null || o.getWorld() != sceneCentre.getWorld()) return 0;
        double a = Math.toRadians(sceneLacet);
        double d = (o.getX() - sceneCentre.getX()) * -Math.sin(a) + (o.getZ() - sceneCentre.getZ()) * Math.cos(a);
        return d > 0.5 ? 1 : d < -0.5 ? -1 : 0;
    }

    /** Distance vers le public (+ = plus près du public), en blocs. */
    private double avance(Projecteur p) {
        if (sceneCentre == null) return 0;
        Location o = p.origine();
        if (o == null) return 0;
        double a = Math.toRadians(sceneLacet);
        return (o.getX() - sceneCentre.getX()) * -Math.sin(a) + (o.getZ() - sceneCentre.getZ()) * Math.cos(a);
    }

    /**
     * Rang d'un projecteur sur sa poutre : les projecteurs alignés à la même position gauche/droite (même poutre
     * perpendiculaire) sont numérotés de l'avant vers l'arrière. Sert aux vagues : chaque poutre ondule pareil.
     */
    private int rangSurPoutre(Projecteur p, List<Projecteur> l) {
        double x = lateral(p), z = avance(p);
        int r = 0;
        for (Projecteur q : l) if (q != p && Math.abs(lateral(q) - x) < 1.0 && avance(q) > z + 0.01) r++;
        return r;
    }

    /** Position de gauche à droite vue du public (pour ordonner les vagues). */
    private double lateral(Projecteur p) {
        if (sceneCentre == null) return 0;
        Location o = p.origine();
        if (o == null) return 0;
        double a = Math.toRadians(sceneLacet + 270);
        return (o.getX() - sceneCentre.getX()) * -Math.sin(a) + (o.getZ() - sceneCentre.getZ()) * Math.cos(a);
    }

    private String zone(Projecteur p) {
        if (sceneCentre == null) return "";
        int c = cote(p), d = profondeur(p);
        String pr = d > 0 ? "avant" : d < 0 ? "arrière" : "milieu";
        String co = c > 0 ? "droite" : c < 0 ? "gauche" : "centre";
        return pr + "-" + co;
    }

    /**
     * Pan « scène » (degrés, + = vers la droite vue du public, 0 = droit vers le public) converti en pan
     * propre au projecteur. Sans repère de scène, le pan reste celui du projecteur (+ = sa droite).
     */
    private float panPropre(Projecteur p, float panScene) {
        if (sceneCentre == null) return panScene;
        float lacetMonde = sceneLacet - panScene;
        return Projecteur.normaliser(lacetMonde - p.lacetBase);
    }

    // ---------------------------------------------------------------- détection des objets du datapack

    private static String modele(Entity e) {
        if (!(e instanceof ItemDisplay d)) return "";
        ItemStack it = d.getItemStack();
        if (it == null || !it.hasItemMeta()) return "";
        ItemMeta m = it.getItemMeta();
        NamespacedKey k = m.hasItemModel() ? m.getItemModel() : null;
        return k == null ? "" : k.getKey();
    }

    /** Ajoute la lyre ou le PAR le plus proche du bloc visé. */
    private void ajouter(Player j, String nom, String groupe) {
        if (projecteurs.containsKey(nom)) {
            j.sendMessage("§cUn projecteur « " + nom + " » existe déjà.");
            return;
        }
        Block b = j.getTargetBlockExact(32);
        Location visee = b != null ? b.getLocation().add(0.5, 0.5, 0.5) : j.getEyeLocation();
        Entity choix = null;
        double meilleur = 9;
        for (Entity e : visee.getWorld().getNearbyEntities(visee, 2.5, 2.5, 2.5, en -> en instanceof ItemDisplay)) {
            String m = modele(e);
            if (!(m.startsWith("lyre_tete") || m.equals("par_led") || m.equals("par_suspendu") || m.equals("barre_led")
                    || m.startsWith("neon_") || m.equals("dj_booth_facade"))) continue;
            if (dejaPris(e.getUniqueId())) continue;
            double d = e.getLocation().distanceSquared(visee);
            if (d < meilleur) {
                meilleur = d;
                choix = e;
            }
        }
        if (choix == null) {
            j.sendMessage("§cAucune lyre, PAR, barre LED ou néon libre près du bloc visé (posés avec /function wz_scene:objets).");
            return;
        }
        String m = modele(choix);
        Projecteur.Type type = m.startsWith("lyre_tete") ? Projecteur.Type.LYRE
                : m.equals("barre_led") ? Projecteur.Type.LED
                : (m.startsWith("neon_") || m.equals("dj_booth_facade")) ? Projecteur.Type.NEON : Projecteur.Type.PAR;
        float repos = m.contains("suspend") ? -22.5f : 22.5f;
        UUID socle = null;
        if (type == Projecteur.Type.LYRE) {
            for (Entity e : choix.getNearbyEntities(0.3, 0.3, 0.3)) {
                String ms = modele(e);
                if (ms.equals("lyre_socle") || ms.equals("lyre_suspendue")) {
                    socle = e.getUniqueId();
                    break;
                }
            }
        }
        float lacetBase = Projecteur.normaliser(choix.getLocation().getYaw() + 180);
        Projecteur p = new Projecteur(nom, groupe, type, choix.getWorld().getName(), choix.getUniqueId(), socle, repos, lacetBase);
        p.plugin = this;
        projecteurs.put(nom, p);
        sauver();
        j.sendMessage("§a" + libelle(type) + " « " + nom + " » ajoutée"
                + (groupe.isEmpty() ? "" : " au groupe « " + groupe + " »") + ". Essaie : §e/lumiere allumer " + nom + " bleu");
    }

    private boolean dejaPris(UUID id) {
        for (Projecteur p : projecteurs.values()) if (p.tete.equals(id)) return true;
        return false;
    }

    // ---------------------------------------------------------------- commandes

    static final List<String> ZONES = List.of("avant", "arriere", "milieu", "gauche", "droite", "centre");

    /**
     * Cible : nom, groupe, « tout », une zone (avant, arriere, gauche, droite, milieu, centre, ou
     * combinées : avant-gauche), ou un groupe suivi d'une zone (lyres.avant-gauche).
     */
    private List<Projecteur> cible(CommandSender s, String c) {
        List<Projecteur> l = new ArrayList<>();
        String base = c, filtre = null;
        int point = c.indexOf('.');
        if (point > 0) {
            base = c.substring(0, point);
            filtre = c.substring(point + 1);
        } else if (estZone(c)) {
            base = "tout";
            filtre = c;
        }
        if (base.equalsIgnoreCase("tout")) l.addAll(projecteurs.values());
        else if (projecteurs.containsKey(base)) l.add(projecteurs.get(base));
        else for (Projecteur p : projecteurs.values()) if (p.groupe.equalsIgnoreCase(base)) l.add(p);
        if (filtre != null) {
            if (sceneCentre == null) {
                s.sendMessage("§cLes zones ont besoin du repère de scène : §e/lumiere scene");
                return new ArrayList<>();
            }
            String[] mots = filtre.toLowerCase(Locale.ROOT).replace("arrière", "arriere").split("-");
            l.removeIf(p -> {
                for (String m : mots) {
                    boolean ok = switch (m) {
                        case "avant" -> profondeur(p) > 0;
                        case "arriere" -> profondeur(p) < 0;
                        case "milieu" -> profondeur(p) == 0;
                        case "gauche" -> cote(p) < 0;
                        case "droite" -> cote(p) > 0;
                        case "centre" -> cote(p) == 0;
                        default -> false;
                    };
                    if (!ok) return true;
                }
                return false;
            });
        }
        if (l.isEmpty()) s.sendMessage("§cAucun projecteur pour « " + c + " ».");
        // ordre de gauche à droite vu du public : les vagues (décalage) se propagent dans ce sens
        if (sceneCentre != null) l.sort(java.util.Comparator.comparingDouble((Projecteur p) -> Math.round(lateral(p) * 2) / 2.0)
                .thenComparing(java.util.Comparator.comparingDouble(this::avance).reversed()));
        return l;
    }

    private static boolean estZone(String c) {
        for (String m : c.toLowerCase(Locale.ROOT).replace("arrière", "arriere").split("-")) {
            if (!ZONES.contains(m)) return false;
        }
        return true;
    }

    private static Float nombre(CommandSender s, String v) {
        try {
            return Float.parseFloat(v.replace(',', '.'));
        } catch (NumberFormatException e) {
            s.sendMessage("§c« " + v + " » n'est pas un nombre.");
            return null;
        }
    }

    private static Material couleur(CommandSender s, String v) {
        Material m = COULEURS.get(v.toLowerCase(Locale.ROOT));
        if (m == null) s.sendMessage("§cCouleurs : " + String.join(", ", COULEURS.keySet()));
        return m;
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
        String sous = a[0].toLowerCase(Locale.ROOT);
        switch (sous) {
            case "ajouter" -> {
                if (!(s instanceof Player j)) {
                    s.sendMessage("§cÀ faire en jeu, en visant la lyre ou le PAR.");
                    return true;
                }
                if (a.length < 2) {
                    s.sendMessage("§c/lumiere ajouter <nom> [groupe]");
                    return true;
                }
                ajouter(j, a[1], a.length >= 3 ? a[2] : "");
            }
            case "retirer" -> {
                if (a.length < 2 || !projecteurs.containsKey(a[1])) {
                    s.sendMessage("§c/lumiere retirer <nom>");
                    return true;
                }
                Projecteur retire = projecteurs.remove(a[1]);
                retire.eteindre();
                retire.supprimerFaisceau();
                sauver();
                s.sendMessage("§aProjecteur retiré de la liste (l'objet reste en place).");
            }
            case "groupe" -> {
                if (a.length < 3) {
                    s.sendMessage("§c/lumiere groupe <nom|groupe> <nouveau groupe>");
                    return true;
                }
                for (Projecteur p : cible(s, a[1])) p.groupe = a[2];
                sauver();
                s.sendMessage("§aGroupe mis à jour.");
            }
            case "liste" -> liste(s);
            case "style" -> {
                if (a.length < 2 || !List.of("fondu", "verre").contains(a[1].toLowerCase(Locale.ROOT))) {
                    s.sendMessage("§c/lumiere style <fondu|verre> §7(fondu : cônes du resource pack ; verre : anciens faisceaux pleins)");
                    return true;
                }
                getConfig().set("faisceaux", a[1].toLowerCase(Locale.ROOT));
                saveConfig();
                for (Projecteur p : projecteurs.values()) p.refaireFaisceau();
                s.sendMessage("§aFaisceaux : " + a[1].toLowerCase(Locale.ROOT) + ".");
            }
            case "scene" -> {
                if (!(s instanceof Player j)) {
                    s.sendMessage("§cÀ faire en jeu : au centre de la scène, en regardant le public.");
                    return true;
                }
                sceneCentre = j.getLocation().clone();
                sceneLacet = Projecteur.normaliser(j.getLocation().getYaw());
                sauverScene();
                Map<String, Integer> rep = new java.util.TreeMap<>();
                for (Projecteur p : projecteurs.values()) rep.merge(zone(p), 1, Integer::sum);
                s.sendMessage("§aRepère de scène enregistré. Les pans sont comptés depuis le public (+ = vers sa droite).");
                StringBuilder sb = new StringBuilder("§7Répartition vue du public : ");
                rep.forEach((z, n) -> sb.append("§f").append(z).append(" §7").append(n).append("  "));
                s.sendMessage(sb.toString());
                s.sendMessage("§7Zones utilisables comme cible : avant, arriere, gauche, droite, avant-gauche… ou lyres.avant");
            }
            default -> {
                if (a.length < 2) {
                    aide(s);
                    return true;
                }
                List<Projecteur> l = cible(s, a[1]);
                if (l.isEmpty()) return true;
                piloter(s, sous, l, a);
            }
        }
        return true;
    }

    private void piloter(CommandSender s, String sous, List<Projecteur> l, String[] args) {
        String[] a = args;
        switch (sous) {
            case "allumer" -> {
                Material m = a.length >= 3 ? couleur(s, a[2]) : null;
                if (a.length >= 3 && m == null) return;
                for (Projecteur p : l) {
                    if (m != null) p.couleur = m;
                    allumer(p);
                }
            }
            case "eteindre" -> {
                retirerDesEffets(l);
                l.forEach(Projecteur::eteindre);
            }
            case "chenillard", "arcenciel", "alterner", "remplir" -> {
                Effet e = new Effet();
                e.type = sous;
                if (sous.equals("alterner")) {
                    if (a.length < 5) {
                        s.sendMessage("§c/lumiere alterner <cible> <couleur1> <couleur2> <ticks>");
                        return;
                    }
                    e.c1 = couleur(s, a[2]);
                    e.c2 = e.c1 == null ? null : couleur(s, a[3]);
                    Float t = e.c2 == null ? null : nombre(s, a[4]);
                    if (t == null) return;
                    e.pas = Math.max(1, t);
                } else {
                    if (a.length < 3) {
                        s.sendMessage(sous.equals("remplir") ? "§c/lumiere remplir <cible> <ticks_par_pas> §7(s'allument un à un de gauche à droite, vu du public)"
                                : sous.equals("chenillard")
                                ? "§c/lumiere chenillard <cible> <ticks_par_pas> [nombre_allumés] [" + String.join("|", SENS) + "]"
                                : "§c/lumiere arcenciel <cible> <ticks_par_pas> [écart_entre_voisins]");
                        return;
                    }
                    Float t = nombre(s, a[2]);
                    Float x = a.length >= 4 ? nombre(s, a[3]) : Float.valueOf(1);
                    if (t == null || x == null) return;
                    e.pas = Math.max(1, t);
                    if (sous.equals("chenillard")) {
                        e.largeur = Math.max(1, x.intValue());
                        if (!ordonner(s, e, l, a.length >= 5 ? a[4].toLowerCase(Locale.ROOT) : "droite")) return;
                    }
                    else e.decalage = x.intValue();
                }
                retirerDesEffets(l);
                e.membres = new ArrayList<>(l);
                e.debut = tick;
                e.prochain = tick;
                for (Projecteur p : l) {
                    if (!p.allume) allumer(p);
                    if (sous.equals("remplir")) {
                        p.visible = false;
                        p.appliquerVisibilite(this);
                    }
                }
                effets.add(e);
            }
            case "flash" -> {
                Float t = a.length >= 3 ? nombre(s, a[2]) : Float.valueOf(4);
                if (t == null) return;
                for (Projecteur p : l) {
                    if (!p.allume) continue;
                    p.afficherTemporaire(Material.WHITE_STAINED_GLASS);
                    if (!p.visible) {
                        p.visible = true;
                        p.appliquerVisibilite(this);
                        p.afficherTemporaire(Material.WHITE_STAINED_GLASS);
                    }
                    p.finFlash = tick + Math.max(1, t.intValue());
                }
            }
            case "incliner" -> {
                if (a.length < 3) {
                    s.sendMessage("§c/lumiere incliner <cible> <inclinaison> [pan] [ticks] §7(PAR ; -90 = vers le sol, 0 = horizontal, pan + = sa droite)");
                    return;
                }
                Float el = nombre(s, a[2]);
                Float pan = a.length >= 4 ? nombre(s, a[3]) : null;
                Float t = a.length >= 5 ? nombre(s, a[4]) : Float.valueOf(10);
                if (el == null || (a.length >= 4 && pan == null) || t == null) return;
                int n = 0;
                for (Projecteur p : l) {
                    if (p.type != Projecteur.Type.PAR) continue;
                    p.plugin = this;
                    p.orienter(pan != null ? Math.max(-90, Math.min(90, pan)) : p.pan, el, t.intValue());
                    n++;
                }
                if (n == 0) {
                    s.sendMessage("§e/lumiere incliner ne règle que les PAR (les lyres se pilotent avec viser).");
                    return;
                }
                sauver();
                s.sendMessage("§a" + n + " PAR réglé(s) : inclinaison §f" + el + "°§a" + (pan != null ? ", pan §f" + pan + "°" : "") + "§a.");
            }
            case "longueur" -> {
                if (a.length < 3) {
                    s.sendMessage("§c/lumiere longueur <cible> <blocs> §7(0 = valeur par défaut)");
                    return;
                }
                Float lg = nombre(s, a[2]);
                if (lg == null) return;
                for (Projecteur p : l) {
                    p.plugin = this;
                    p.changerLongueur(Math.max(0, Math.min(128, lg)));
                }
                sauver();
                s.sendMessage("§aLongueur des faisceaux : §f" + (lg <= 0 ? "par défaut" : lg + " blocs") + "§a.");
            }
            case "couleur" -> {
                if (a.length < 3) {
                    s.sendMessage("§c/lumiere couleur <cible> <couleur>");
                    return;
                }
                Material m = couleur(s, a[2]);
                if (m != null) for (Projecteur p : l) p.changerCouleur(m);
            }
            case "placer" -> placer(s, l, a);
            case "viser" -> {
                if (a.length < 4) {
                    s.sendMessage("§c/lumiere viser <cible> <pan> <inclinaison> [ticks]");
                    return;
                }
                Float pan = nombre(s, a[2]), el = nombre(s, a[3]);
                Float t = a.length >= 5 ? nombre(s, a[4]) : Float.valueOf(20);
                if (pan == null || el == null || t == null) return;
                for (Projecteur p : lyres(s, l)) {
                    p.balayage = null;
                    bouger(p, panPropre(p, pan), el, t.intValue());
                }
                if (sceneCentre == null) s.sendMessage("§7Astuce : §e/lumiere scene §7pour que toutes les lyres visent dans le même repère.");
            }
            case "eventail" -> {
                if (a.length < 4) {
                    s.sendMessage("§c/lumiere eventail <cible> <ouverture> <inclinaison> [ticks] §7(+ = vers l'extérieur)");
                    return;
                }
                if (sceneCentre == null) {
                    s.sendMessage("§cIl faut d'abord le repère de scène : §e/lumiere scene");
                    return;
                }
                Float ouv = nombre(s, a[2]), el = nombre(s, a[3]);
                Float t = a.length >= 5 ? nombre(s, a[4]) : Float.valueOf(20);
                if (ouv == null || el == null || t == null) return;
                for (Projecteur p : lyres(s, l)) {
                    p.balayage = null;
                    bouger(p, panPropre(p, ouv * cote(p)), el, t.intValue());
                }
            }
            case "pointer" -> {
                if (a.length < 5) {
                    s.sendMessage("§c/lumiere pointer <cible> <x> <y> <z> [ticks]");
                    return;
                }
                Float x = nombre(s, a[2]), y = nombre(s, a[3]), z = nombre(s, a[4]);
                Float t = a.length >= 6 ? nombre(s, a[5]) : Float.valueOf(20);
                if (x == null || y == null || z == null || t == null) return;
                for (Projecteur p : lyres(s, l)) {
                    Location o = p.origine();
                    if (o == null) continue;
                    Location dir = o.clone();
                    dir.setDirection(new Location(o.getWorld(), x, y, z).toVector().subtract(o.toVector()));
                    p.balayage = null;
                    p.plugin = this;
                    bouger(p, Projecteur.normaliser(dir.getYaw() - p.lacetBase), -dir.getPitch(), t.intValue());
                }
            }
            case "balayage" -> {
                boolean miroir = a.length > 0 && a[a.length - 1].equalsIgnoreCase("miroir");
                if (miroir) a = java.util.Arrays.copyOf(a, a.length - 1);
                if (miroir && sceneCentre == null) {
                    s.sendMessage("§cLe mode miroir a besoin du repère de scène : §e/lumiere scene");
                    return;
                }
                if (a.length < 5) {
                    s.sendMessage("§c/lumiere balayage <cible> <pan_min> <pan_max> <ticks_aller> [décalage_ticks] [inclinaison] [miroir]");
                    return;
                }
                Float p1 = nombre(s, a[2]), p2 = nombre(s, a[3]), d = nombre(s, a[4]);
                Float dec = a.length >= 6 ? nombre(s, a[5]) : Float.valueOf(0);
                Float el = a.length >= 7 ? nombre(s, a[6]) : null;
                if (p1 == null || p2 == null || d == null || dec == null || (a.length >= 7 && el == null)) return;
                List<Projecteur> ly = lyres(s, l);
                // vague : sur des poutres perpendiculaires, elle part de l'avant de chaque poutre en même temps ;
                // sinon (projecteurs alignés de gauche à droite), elle va de gauche à droite
                boolean poutres = false;
                for (Projecteur p : ly) if (rangSurPoutre(p, ly) > 0) { poutres = true; break; }
                int i = 0;
                for (Projecteur p : ly) {
                    int rang = poutres ? rangSurPoutre(p, ly) : i;
                    i++;
                    Projecteur.Balayage b = new Projecteur.Balayage();
                    int sens = miroir && cote(p) < 0 ? -1 : 1;   // à gauche, le mouvement est inversé
                    b.panA = panPropre(p, p1 * sens);
                    b.panB = panPropre(p, p2 * sens);
                    b.demi = Math.max(2, d.intValue());
                    b.elevation = el != null ? el : p.elevation;
                    b.prochain = tick + (long) (dec * rang);
                    if (!p.allume || surgit(p)) {
                        // éteinte ou tout juste rallumée : elle commence directement au début du balayage
                        bouger(p, b.panA, b.elevation, 10);
                        b.prochain += 2;
                    }
                    p.balayage = b;
                }
            }
            case "strobe" -> {
                if (a.length < 3) {
                    s.sendMessage("§c/lumiere strobe <cible> <période_ticks> (0 = arrêt)");
                    return;
                }
                Float per = nombre(s, a[2]);
                if (per == null) return;
                for (Projecteur p : l) {
                    p.strobe = Math.max(0, per.intValue());
                    p.prochainStrobe = tick;
                    if (p.strobe == 0 && !p.visible) {
                        p.visible = true;
                        p.appliquerVisibilite(this);
                    }
                }
            }
            case "stop" -> {
                retirerDesEffets(l);
                for (Projecteur p : l) {
                    p.balayage = null;
                    p.strobe = 0;
                    if (!p.visible) {
                        p.visible = true;
                        p.appliquerVisibilite(this);
                    }
                }
            }
            case "repos" -> {
                Float t = a.length >= 3 ? nombre(s, a[2]) : Float.valueOf(20);
                if (t == null) return;
                for (Projecteur p : lyres(s, l)) {
                    p.balayage = null;
                    bouger(p, 0, p.repos, t.intValue());
                }
            }
            default -> aide(s);
        }
    }

    static final List<String> SENS = List.of("droite", "gauche", "rebond", "centre", "bords", "avant", "arriere");

    /**
     * Rang de chaque projecteur dans le chenillard. centre : du milieu vers les bords, symétrique ; bords : l'inverse ;
     * arriere : de l'avant vers le fond, toutes les poutres ensemble ; avant : l'inverse.
     */
    private boolean ordonner(CommandSender s, Effet e, List<Projecteur> l, String sens) {
        if (!SENS.contains(sens)) {
            s.sendMessage("§cSens du chenillard : " + String.join(", ", SENS));
            return false;
        }
        int n = l.size();
        e.rangs = new int[n];
        e.nbRangs = n;
        e.rebond = sens.equals("rebond");
        boolean largeurSym = sens.equals("centre") || sens.equals("bords");
        boolean profondeur = sens.equals("avant") || sens.equals("arriere");
        if (!largeurSym && !profondeur) {
            for (int i = 0; i < n; i++) e.rangs[i] = sens.equals("gauche") ? n - 1 - i : i;
            return true;
        }
        if (sceneCentre == null) {
            s.sendMessage("§cCe sens a besoin du repère de scène : §e/lumiere scene");
            return false;
        }
        long[] v = new long[n];
        TreeSet<Long> valeurs = new TreeSet<>();
        double milieu = 0;                         // milieu du groupe, plutôt que le repère posé à la main
        if (largeurSym) {
            double mn = Double.MAX_VALUE, mx = -Double.MAX_VALUE;
            for (Projecteur p : l) {
                mn = Math.min(mn, lateral(p));
                mx = Math.max(mx, lateral(p));
            }
            milieu = (mn + mx) / 2;
        }
        for (int i = 0; i < n; i++) {
            v[i] = Math.round(largeurSym ? Math.abs(lateral(l.get(i)) - milieu) : avance(l.get(i)));
            valeurs.add(v[i]);
        }
        List<Long> ordre = new ArrayList<>(valeurs);
        boolean inverse = sens.equals("bords") || sens.equals("arriere");
        e.nbRangs = ordre.size();
        for (int i = 0; i < n; i++) {
            int r = ordre.indexOf(v[i]);
            e.rangs[i] = inverse ? e.nbRangs - 1 - r : r;
        }
        return true;
    }

    /** Sort ces projecteurs des effets de groupe en cours (un effet vide disparaît). */
    // ---------------------------------------------------------------- déplacement de la scène (WzScene)

    private final Set<String> aDeplacer = new HashSet<>();

    /**
     * Appelé par WzScene. « scene-preparer » éteint les projecteurs de la région avant le déplacement ;
     * « scene-deplacer », une fois les entités déplacées par WzScene (mêmes UUID), recale leur orientation et le repère.
     */
    private void sceneDeplacement(CommandSender s, String[] a) {
        Transfo t = Transfo.lire(a, 1);
        if (t == null) {
            s.sendMessage("§cArguments de déplacement invalides.");
            return;
        }
        if (a[0].equalsIgnoreCase("scene-preparer")) {
            aDeplacer.clear();
            List<Projecteur> l = new ArrayList<>();
            for (Projecteur p : projecteurs.values()) {
                Entity e = p.entiteTete();
                if (e != null && t.dans(e.getLocation())) {
                    aDeplacer.add(p.nom);
                    l.add(p);
                }
            }
            retirerDesEffets(l);
            l.forEach(Projecteur::eteindre);
            l.forEach(Projecteur::supprimerFaisceau);
            s.sendMessage("§7WzLumieres : " + l.size() + " projecteur(s) éteint(s) avant le déplacement.");
            return;
        }
        int n = 0;
        for (String nom : aDeplacer) {
            Projecteur p = projecteurs.get(nom);
            if (p == null) continue;
            p.lacetBase = t.lacet(p.lacetBase);
            p.orienter(p.pan, p.elevation, 0);
            n++;
        }
        aDeplacer.clear();
        if (sceneCentre != null && t.dans(sceneCentre)) {
            sceneCentre = t.location(sceneCentre);
            sceneLacet = t.lacet(sceneLacet);
            sauverScene();
        }
        sauver();
        s.sendMessage("§7WzLumieres : " + n + " projecteur(s) recalé(s), à rallumer.");
    }

    private void retirerDesEffets(List<Projecteur> l) {
        for (Effet e : effets) e.membres.removeAll(l);
        effets.removeIf(e -> e.membres.isEmpty());
    }

    static String libelle(Projecteur.Type t) {
        return switch (t) {
            case LYRE -> "Lyre";
            case PAR -> "PAR";
            case LED -> "Barre LED";
            case NEON -> "Néon";
        };
    }

    private void allumer(Projecteur p) {
        boolean depuisLeNoir = !p.allume;
        p.allumer(this);
        if (!depuisLeNoir) return;
        p.allumeLe = tick;
        if (p.type != Projecteur.Type.LYRE) p.orienter(p.pan, p.elevation, 0);
    }

    /** Rallumée à cet instant, sans avoir été placée dans le noir. */
    private boolean surgit(Projecteur p) {
        return p.allume && p.allumeLe == tick && !p.placee;
    }

    /**
     * Mouvement d'une lyre. Si elle vient d'être rallumée au même instant, elle apparaît directement en place au lieu
     * de balayer la scène depuis son ancienne position ; si elle a été placée exprès dans le noir, le mouvement est joué.
     */
    private void bouger(Projecteur p, float pan, float elevation, int ticks) {
        p.plugin = this;
        if (!p.allume) p.placee = true;
        p.orienter(pan, elevation, surgit(p) ? 0 : ticks);
    }

    /** « placer <cible> <ticks> <viser|eventail|balayage> … » : met les lyres éteintes en position dans le noir. */
    private void placer(CommandSender s, List<Projecteur> l, String[] a) {
        if (a.length < 5 || !List.of("viser", "eventail", "balayage").contains(a[3].toLowerCase(Locale.ROOT))) {
            s.sendMessage("§c/lumiere placer <cible> <ticks> <viser|eventail|balayage> <réglages…> §7(lyres éteintes seulement)");
            return;
        }
        Float t = nombre(s, a[2]);
        if (t == null) return;
        List<Projecteur> noires = new ArrayList<>();
        for (Projecteur p : l) if (p.type == Projecteur.Type.LYRE && !p.allume) noires.add(p);
        if (noires.isEmpty()) return;
        String sous = a[3].toLowerCase(Locale.ROOT);
        List<String> b = new ArrayList<>(List.of(sous, a[1]));
        b.addAll(java.util.Arrays.asList(a).subList(4, a.length));
        if (!sous.equals("balayage")) {
            while (b.size() > 4) b.remove(b.size() - 1);
            b.add(String.valueOf(t.intValue()));
        }
        piloter(s, sous, noires, b.toArray(new String[0]));
        if (sous.equals("balayage")) for (Projecteur p : noires) p.balayage = null;
    }

    private static List<Projecteur> lyres(CommandSender s, List<Projecteur> l) {
        List<Projecteur> r = new ArrayList<>();
        for (Projecteur p : l) if (p.type == Projecteur.Type.LYRE) r.add(p);
        if (r.isEmpty()) s.sendMessage("§eLes PAR et les barres LED sont fixes : seules les lyres bougent.");
        return r;
    }

    private void liste(CommandSender s) {
        s.sendMessage("§6Projecteurs (" + projecteurs.size() + ") :");
        for (Projecteur p : projecteurs.values()) {
            String etat = !p.allume ? "§8éteint" : "§a" + nomCouleur(p.couleur)
                    + (p.balayage != null ? " §7balayage" : "") + (p.strobe > 0 ? " §7strobe" : "");
            s.sendMessage("§e" + p.nom + " §7" + libelle(p.type).toLowerCase(Locale.ROOT)
                    + (p.groupe.isEmpty() ? "" : " [" + p.groupe + "]")
                    + (sceneCentre == null ? "" : " §7" + zone(p))
                    + (p.entiteTete() == null ? " §c(introuvable ici)" : "")
                    + " — " + etat);
        }
    }

    private static String nomCouleur(Material m) {
        for (var e : COULEURS.entrySet()) if (e.getValue() == m) return e.getKey();
        return m.name();
    }

    private void aide(CommandSender s) {
        s.sendMessage("§6WzLumières §7— cible = nom, groupe, « tout », zone (avant, arriere, gauche, droite, avant-gauche…) ou groupe.zone");
        s.sendMessage("§e/lumiere ajouter <nom> [groupe] §7: en visant une lyre ou un PAR posés par wz_scene");
        s.sendMessage("§e/lumiere allumer <cible> [couleur] §7| §eeteindre <cible> §7| §ecouleur <cible> <couleur>");
        s.sendMessage("§e/lumiere scene §7: au centre de la scène, en regardant le public (repère commun)");
        s.sendMessage("§e/lumiere viser <cible> <pan> <inclinaison> [ticks] §7: toutes dans la même direction (pan + = droite du public)");
        s.sendMessage("§e/lumiere eventail <cible> <ouverture> <inclinaison> [ticks] §7: symétrique gauche/droite (+ = vers l'extérieur)");
        s.sendMessage("§e/lumiere pointer <cible> <x> <y> <z> [ticks] §7: croiser les faisceaux sur un point");
        s.sendMessage("§e/lumiere balayage <cible> <pan_min> <pan_max> <ticks> [décalage] [inclinaison] [miroir]");
        s.sendMessage("§e/lumiere strobe <cible> <ticks> §7| §estop <cible> §7| §erepos <cible> [ticks]");
        s.sendMessage("§e/lumiere longueur <cible> <blocs> §7: longueur des faisceaux (0 = config.yml)");
        s.sendMessage("§e/lumiere incliner <cible> <inclinaison> [pan] [ticks] §7: règle les PAR (-90 = sol, 0 = horizontal ; posés à ±22,5)");
        s.sendMessage("§e/lumiere chenillard <cible> <ticks> [nb] §7| §earcenciel <cible> <ticks> [écart] §7| §ealterner <cible> <c1> <c2> <ticks> §7| §eflash <cible> [ticks]");
        s.sendMessage("§e/lumiere remplir <cible> <ticks> §7: les néons (ou projecteurs) s'allument un à un de gauche à droite (vu du public) et restent allumés");
        s.sendMessage("§e/lumiere liste §7| §eretirer <nom> §7| §egroupe <cible> <groupe>");
        s.sendMessage("§7Couleurs : " + String.join(", ", COULEURS.keySet()));
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> c = new ArrayList<>();
        if (a.length == 1) {
            c.addAll(List.of("aide", "ajouter", "retirer", "groupe", "liste", "scene", "style", "allumer", "eteindre", "couleur", "viser", "placer", "eventail",
                    "pointer", "balayage", "strobe", "stop", "repos", "longueur", "incliner", "chenillard", "remplir", "arcenciel", "alterner", "flash"));
        } else if (a.length == 2 && !a[0].equalsIgnoreCase("ajouter") && !a[0].equalsIgnoreCase("liste")
                && !a[0].equalsIgnoreCase("scene")) {
            TreeSet<String> n = new TreeSet<>(projecteurs.keySet());
            for (Projecteur p : projecteurs.values()) if (!p.groupe.isEmpty()) n.add(p.groupe);
            n.add("tout");
            if (sceneCentre != null) {
                for (String z : List.of("avant", "arriere", "gauche", "droite", "avant-gauche", "avant-droite",
                        "arriere-gauche", "arriere-droite")) n.add(z);
            }
            c.addAll(n);
        } else if ((a.length == 3 && (a[0].equalsIgnoreCase("allumer") || a[0].equalsIgnoreCase("couleur")
                || a[0].equalsIgnoreCase("alterner"))) || (a.length == 4 && a[0].equalsIgnoreCase("alterner"))) {
            c.addAll(COULEURS.keySet());
        } else if (a.length == 5 && a[0].equalsIgnoreCase("chenillard")) {
            c.addAll(SENS);
        } else if (a.length >= 3 && a.length <= 5 && a[0].equalsIgnoreCase("pointer") && s instanceof Player j) {
            Block b = j.getTargetBlockExact(64);
            if (b != null) c.add(String.valueOf(a.length == 3 ? b.getX() : a.length == 4 ? b.getY() : b.getZ()));
        }
        String debut = a[a.length - 1].toLowerCase(Locale.ROOT);
        c.removeIf(x -> !x.toLowerCase(Locale.ROOT).startsWith(debut));
        return c;
    }
}
