package fr.wozorfoz.pyro;

import org.bukkit.Bukkit;
import org.bukkit.Color;
import org.bukkit.FireworkEffect;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.SoundCategory;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.data.BlockData;
import org.bukkit.block.data.type.Light;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabExecutor;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Firework;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.inventory.meta.FireworkMeta;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.Vector;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeSet;
import java.util.concurrent.ThreadLocalRandom;
import java.util.logging.Level;

/**
 * Pyrotechnie de scène sans danger : uniquement des particules, des sons et des feux d'artifice
 * qui ne blessent personne. Aucun bloc n'est posé, aucun feu n'est allumé.
 *
 * Léger : un effet en cours envoie un ou deux paquets de particules groupées par tick, et rien
 * quand aucun effet ne tourne.
 */
public final class PyroPlugin extends JavaPlugin implements TabExecutor, Listener {

    enum Type { FLAMMES, CO2, FUMEE, POINT }

    static final class Appareil {
        String nom, groupe, monde;
        Type type;
        double x, y, z;
        float lacet;   // direction de l'avant de l'appareil (lacet Minecraft)

        Location base() {
            World w = Bukkit.getWorld(monde);
            return w == null ? null : new Location(w, x, y, z);
        }

        Vector avant() {
            double a = Math.toRadians(lacet);
            return new Vector(-Math.sin(a), 0, Math.cos(a));
        }

        /** Axe de la buse du canon à CO2 : vers l'avant, relevée de 22,5°. */
        Vector jet() {
            double a = Math.toRadians(22.5);
            return avant().multiply(Math.cos(a)).setY(Math.sin(a));
        }

        /** Sortie de l'effet : buse du lance-flammes, du canon, de la machine, ou le point lui-même. */
        Location sortie() {
            Location b = base();
            if (b == null) return null;
            return switch (type) {
                case FLAMMES -> b.add(0, -0.5 + 11 / 16.0, 0);
                case CO2 -> b.add(avant().multiply(6.3 / 16.0)).add(0, -0.5 + 9.1 / 16.0, 0);
                case FUMEE -> b.add(avant().multiply(10.4 / 16.0)).add(0, -0.5 + 3.5 / 16.0, 0);
                case POINT -> b;
            };
        }
    }

    static final class Effet {
        Appareil a;
        String type;
        long fin;
        double hauteur;
        Color couleur;
        int rayon;
        final List<Block> lumieres = new ArrayList<>();
    }

    static final Map<String, Color> COULEURS = new LinkedHashMap<>();

    static {
        COULEURS.put("blanc", Color.WHITE);
        COULEURS.put("rouge", Color.fromRGB(230, 30, 30));
        COULEURS.put("orange", Color.fromRGB(255, 140, 0));
        COULEURS.put("jaune", Color.fromRGB(255, 220, 40));
        COULEURS.put("or", Color.fromRGB(230, 180, 60));
        COULEURS.put("vert", Color.fromRGB(60, 220, 60));
        COULEURS.put("cyan", Color.fromRGB(40, 220, 220));
        COULEURS.put("bleu", Color.fromRGB(40, 80, 255));
        COULEURS.put("violet", Color.fromRGB(150, 60, 230));
        COULEURS.put("magenta", Color.fromRGB(230, 50, 200));
        COULEURS.put("rose", Color.fromRGB(255, 130, 190));
    }

    static final List<Material> POUDRES = List.of(Material.RED_CONCRETE_POWDER, Material.YELLOW_CONCRETE_POWDER,
            Material.LIME_CONCRETE_POWDER, Material.LIGHT_BLUE_CONCRETE_POWDER, Material.MAGENTA_CONCRETE_POWDER,
            Material.ORANGE_CONCRETE_POWDER, Material.WHITE_CONCRETE_POWDER, Material.PINK_CONCRETE_POWDER);

    private final Map<String, Appareil> appareils = new LinkedHashMap<>();
    private final List<Effet> effets = new ArrayList<>();
    private NamespacedKey cle;
    private File fichier;
    private long tick;

    @Override
    public void onEnable() {
        cle = new NamespacedKey(this, "sans_danger");
        fichier = new File(getDataFolder(), "pyro.yml");
        charger();
        var c = getCommand("pyro");
        if (c != null) {
            c.setExecutor(this);
            c.setTabCompleter(this);
        }
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getScheduler().runTaskTimer(this, this::boucle, 1L, 1L);
    }

    /** Les feux d'artifice de WzPyro ne blessent personne. */
    @EventHandler(ignoreCancelled = true)
    public void sansDanger(EntityDamageByEntityEvent ev) {
        if (ev.getDamager() instanceof Firework f && f.getPersistentDataContainer().has(cle, PersistentDataType.BYTE)) {
            ev.setCancelled(true);
        }
    }

    // ---------------------------------------------------------------- effets

    private void boucle() {
        tick++;
        if (effets.isEmpty()) return;
        Iterator<Effet> it = effets.iterator();
        while (it.hasNext()) {
            Effet e = it.next();
            if (tick > e.fin) {
                eteindre(e);
                it.remove();
                continue;
            }
            Location s = e.a.sortie();
            if (s == null) continue;
            World w = s.getWorld();
            switch (e.type) {
                case "flamme" -> {
                    double h = e.hauteur;
                    w.spawnParticle(Particle.FLAME, s.clone().add(0, h / 2, 0), 14, 0.16, h / 2.6, 0.16, 0.02, null, true);
                    if (tick % 2 == 0) w.spawnParticle(Particle.LAVA, s, 2, 0.1, 0.1, 0.1, 0, null, true);
                    if (tick % 3 == 0) {
                        w.spawnParticle(Particle.LARGE_SMOKE, s.clone().add(0, h, 0), 3, 0.3, 0.3, 0.3, 0.02, null, true);
                    }
                }
                case "co2" -> {
                    // jet le long de l'axe de la buse (vertical pour un point de tir libre), qui s'évase en montant
                    Vector dir = e.a.type == Type.CO2 ? e.a.jet() : new Vector(0, 1, 0);
                    double h = e.hauteur;
                    for (double k = 0.3; k <= h; k += 0.6) {
                        double ev = 0.06 + k * 0.05;
                        Location c = s.clone().add(dir.clone().multiply(k));
                        w.spawnParticle(Particle.CLOUD, c, 2, ev, ev, ev, 0.01, null, true);
                    }
                    if (tick % 2 == 0) {
                        Location c = s.clone().add(dir.clone().multiply(h * 0.7));
                        w.spawnParticle(Particle.SNOWFLAKE, c, 4, 0.4, 0.4, 0.4, 0.01, null, true);
                    }
                }
                case "fumee" -> {
                    if (tick % 2 != 0) break;
                    Location c = s.clone().add(e.a.avant().multiply(1.5));
                    if (e.couleur == null || e.couleur.equals(Color.WHITE)) {
                        w.spawnParticle(Particle.CLOUD, c, 6, 1.2, 0.12, 1.2, 0.01, null, true);
                    } else {
                        w.spawnParticle(Particle.DUST, c.add(0, 0.3, 0), 8, 1.6, 0.25, 1.6, 0,
                                new Particle.DustOptions(e.couleur, 4f), true);
                    }
                }
                case "etincelles" -> {
                    double h = e.hauteur;
                    w.spawnParticle(Particle.FIREWORK, s.clone().add(0, h / 2, 0), 10, 0.1, h / 3, 0.1, 0.06, null, true);
                    w.spawnParticle(Particle.ELECTRIC_SPARK, s.clone().add(0, 0.3, 0), 6, 0.1, 0.1, 0.1, 0.35, null, true);
                }
                case "confettis" -> {
                    if (tick % 2 != 0) break;
                    Location c = s.clone().add(0, e.hauteur, 0);
                    ThreadLocalRandom r = ThreadLocalRandom.current();
                    for (int k = 0; k < 3; k++) {
                        BlockData bd = POUDRES.get(r.nextInt(POUDRES.size())).createBlockData();
                        w.spawnParticle(Particle.FALLING_DUST, c, 8, e.rayon, 0.6, e.rayon, 0, bd, true);
                    }
                }
                default -> { }
            }
        }
    }

    /** Retire les blocs de lumière posés par un effet (seulement s'ils sont toujours là). */
    private static void eteindre(Effet e) {
        for (Block b : e.lumieres) if (b.getType() == Material.LIGHT) b.setType(Material.AIR, false);
        e.lumieres.clear();
    }

    @Override
    public void onDisable() {
        for (Effet e : effets) eteindre(e);
        effets.clear();
    }

    private void son(Location l, Sound s, float volume, float hauteur) {
        l.getWorld().playSound(l, s, SoundCategory.RECORDS, volume, hauteur);
    }

    private void lancer(Appareil a, String type, int ticks, double hauteur, Color couleur, int rayon) {
        Effet e = new Effet();
        e.a = a;
        e.type = type;
        e.fin = tick + Math.max(1, ticks);
        e.hauteur = hauteur;
        e.couleur = couleur;
        e.rayon = rayon;
        effets.removeIf(x -> {
            if (x.a == a && x.type.equals(type)) {
                eteindre(x);
                return true;
            }
            return false;
        });
        effets.add(e);
        Location s = a.sortie();
        if (s == null) return;
        // vraie lumière : les flammes éclairent la scène et le public, les étincelles un peu moins
        int lum = type.equals("flamme") ? 15 : type.equals("etincelles") ? 10 : 0;
        if (lum > 0) {
            for (double k = 1; k <= hauteur; k += 2) {
                Block b = s.clone().add(0, k, 0).getBlock();
                if (b.getType() != Material.AIR && b.getType() != Material.CAVE_AIR) continue;
                Light l = (Light) Material.LIGHT.createBlockData();
                l.setLevel(lum);
                b.setBlockData(l, false);
                e.lumieres.add(b);
            }
        }
        switch (type) {
            case "flamme" -> {
                son(s, Sound.ENTITY_BLAZE_SHOOT, 4f, 0.6f);
                son(s, Sound.ITEM_FIRECHARGE_USE, 3f, 0.7f);
            }
            case "co2" -> son(s, Sound.BLOCK_FIRE_EXTINGUISH, 4f, 0.5f);
            case "fumee" -> son(s, Sound.BLOCK_FIRE_EXTINGUISH, 1f, 1.6f);
            case "etincelles" -> son(s, Sound.ENTITY_FIREWORK_ROCKET_TWINKLE, 3f, 1.2f);
            case "confettis" -> {
                son(s, Sound.ENTITY_FIREWORK_ROCKET_BLAST, 4f, 1f);
                s.getWorld().spawnParticle(Particle.FIREWORK, s.clone().add(0, hauteur, 0), 60, 0.5, 0.5, 0.5, 0.25, null, true);
            }
            default -> { }
        }
    }

    private void feu(Appareil a, FireworkEffect.Type forme, List<Color> couleurs, int puissance) {
        Location s = a.sortie();
        if (s == null) return;
        s.getWorld().spawn(s.clone().add(0, 0.6, 0), Firework.class, f -> {
            FireworkMeta m = f.getFireworkMeta();
            m.addEffect(FireworkEffect.builder().with(forme).withColor(couleurs).withFade(Color.WHITE)
                    .trail(true).flicker(forme == FireworkEffect.Type.STAR || forme == FireworkEffect.Type.BURST).build());
            m.setPower(puissance);
            f.setFireworkMeta(m);
            f.getPersistentDataContainer().set(cle, PersistentDataType.BYTE, (byte) 1);
        });
    }

    // ---------------------------------------------------------------- déplacement de la scène (WzScene)

    /** Appelé par WzScene : arrête les effets de la région, puis recale la position et l'orientation des appareils. */
    private void sceneDeplacement(CommandSender s, String[] a) {
        Transfo t = Transfo.lire(a, 1);
        if (t == null) {
            s.sendMessage("§cArguments de déplacement invalides.");
            return;
        }
        if (a[0].equalsIgnoreCase("scene-preparer")) {
            effets.removeIf(e -> {
                if (!t.dans(e.a.monde, e.a.x, e.a.y, e.a.z)) return false;
                eteindre(e);
                return true;
            });
            return;
        }
        int n = 0;
        for (Appareil ap : appareils.values()) {
            if (!t.dans(ap.monde, ap.x, ap.y, ap.z)) continue;
            double[] p = t.point(ap.x, ap.y, ap.z);
            ap.x = p[0];
            ap.y = p[1];
            ap.z = p[2];
            ap.lacet = t.lacet(ap.lacet);
            n++;
        }
        sauver();
        s.sendMessage("§7WzPyro : " + n + " appareil(s) recalé(s).");
    }

    // ---------------------------------------------------------------- sauvegarde

    private void charger() {
        appareils.clear();
        if (!fichier.exists()) return;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(fichier);
        for (String nom : y.getKeys(false)) {
            ConfigurationSection s = y.getConfigurationSection(nom);
            if (s == null) continue;
            try {
                Appareil a = new Appareil();
                a.nom = nom;
                a.groupe = s.getString("groupe", "");
                a.type = Type.valueOf(s.getString("type"));
                a.monde = s.getString("monde");
                a.x = s.getDouble("x");
                a.y = s.getDouble("y");
                a.z = s.getDouble("z");
                a.lacet = (float) s.getDouble("lacet");
                appareils.put(nom, a);
            } catch (RuntimeException ex) {
                getLogger().warning("Appareil « " + nom + " » illisible dans pyro.yml : " + ex.getMessage());
            }
        }
    }

    private void sauver() {
        YamlConfiguration y = new YamlConfiguration();
        for (Appareil a : appareils.values()) {
            ConfigurationSection s = y.createSection(a.nom);
            s.set("groupe", a.groupe);
            s.set("type", a.type.name());
            s.set("monde", a.monde);
            s.set("x", a.x);
            s.set("y", a.y);
            s.set("z", a.z);
            s.set("lacet", a.lacet);
        }
        try {
            y.save(fichier);
        } catch (IOException e) {
            getLogger().log(Level.WARNING, "Sauvegarde de pyro.yml impossible", e);
        }
    }

    // ---------------------------------------------------------------- commandes

    private static String modele(Entity e) {
        if (!(e instanceof ItemDisplay d) || d.getItemStack() == null || !d.getItemStack().hasItemMeta()) return "";
        ItemMeta m = d.getItemStack().getItemMeta();
        return m.hasItemModel() && m.getItemModel() != null ? m.getItemModel().getKey() : "";
    }

    private List<Appareil> cible(CommandSender s, String c) {
        List<Appareil> l = new ArrayList<>();
        if (c.equalsIgnoreCase("tout")) l.addAll(appareils.values());
        else if (appareils.containsKey(c)) l.add(appareils.get(c));
        else for (Appareil a : appareils.values()) if (a.groupe.equalsIgnoreCase(c)) l.add(a);
        if (l.isEmpty()) s.sendMessage("§cAucun appareil ni groupe « " + c + " ».");
        return l;
    }

    private static Double nombre(CommandSender s, String v) {
        try {
            return Double.parseDouble(v.replace(',', '.'));
        } catch (NumberFormatException e) {
            s.sendMessage("§c« " + v + " » n'est pas un nombre.");
            return null;
        }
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
            case "ajouter", "point" -> enregistrer(s, sous, a);
            case "retirer" -> {
                if (a.length < 2 || appareils.remove(a[1]) == null) {
                    s.sendMessage("§c/pyro retirer <nom>");
                    return true;
                }
                sauver();
                s.sendMessage("§aAppareil retiré de la liste (l'objet reste en place).");
            }
            case "groupe" -> {
                if (a.length < 3) {
                    s.sendMessage("§c/pyro groupe <cible> <groupe>");
                    return true;
                }
                for (Appareil x : cible(s, a[1])) x.groupe = a[2].equals("-") ? "" : a[2];
                sauver();
                s.sendMessage("§aGroupe mis à jour.");
            }
            case "liste" -> {
                s.sendMessage("§6Appareils (" + appareils.size() + ") :");
                for (Appareil x : appareils.values()) {
                    s.sendMessage("§e" + x.nom + " §7" + x.type.name().toLowerCase(Locale.ROOT)
                            + (x.groupe.isEmpty() ? "" : " [" + x.groupe + "]")
                            + String.format(Locale.ROOT, " (%.0f %.0f %.0f)", x.x, x.y, x.z));
                }
            }
            case "stop" -> {
                if (a.length < 2) {
                    s.sendMessage("§c/pyro stop <cible>");
                    return true;
                }
                List<Appareil> l = cible(s, a[1]);
                effets.removeIf(e -> {
                    if (!l.contains(e.a)) return false;
                    eteindre(e);
                    return true;
                });
            }
            case "flamme", "co2", "fumee", "etincelles", "confettis" -> {
                if (a.length < 2) {
                    s.sendMessage("§c/pyro " + sous + " <cible> [durée_ticks] " + (sous.equals("fumee") ? "[couleur]" : "[hauteur]"));
                    return true;
                }
                List<Appareil> l = cible(s, a[1]);
                int defaut = switch (sous) {
                    case "flamme" -> 20;
                    case "co2" -> 30;
                    case "fumee" -> 200;
                    case "etincelles" -> 60;
                    default -> 80;
                };
                Double t = a.length >= 3 ? nombre(s, a[2]) : Double.valueOf(defaut);
                if (t == null) return true;
                double h = switch (sous) {
                    case "flamme" -> 5;
                    case "co2" -> 6;
                    case "etincelles" -> 3;
                    case "confettis" -> 8;
                    default -> 0;
                };
                Color couleur = null;
                if (a.length >= 4) {
                    if (sous.equals("fumee")) {
                        couleur = COULEURS.get(a[3].toLowerCase(Locale.ROOT));
                        if (couleur == null) {
                            s.sendMessage("§cCouleurs : " + String.join(", ", COULEURS.keySet()));
                            return true;
                        }
                    } else {
                        Double hh = nombre(s, a[3]);
                        if (hh == null) return true;
                        h = Math.max(1, Math.min(20, hh));
                    }
                }
                for (Appareil x : l) lancer(x, sous, t.intValue(), h, couleur, 6);
            }
            case "feu" -> {
                if (a.length < 3) {
                    s.sendMessage("§c/pyro feu <cible> <boule|grosse_boule|etoile|explosion|creeper> [couleur,couleur…] [puissance 1-3]");
                    return true;
                }
                FireworkEffect.Type forme = switch (a[2].toLowerCase(Locale.ROOT)) {
                    case "boule" -> FireworkEffect.Type.BALL;
                    case "grosse_boule" -> FireworkEffect.Type.BALL_LARGE;
                    case "etoile" -> FireworkEffect.Type.STAR;
                    case "explosion" -> FireworkEffect.Type.BURST;
                    case "creeper" -> FireworkEffect.Type.CREEPER;
                    default -> null;
                };
                if (forme == null) {
                    s.sendMessage("§cFormes : boule, grosse_boule, etoile, explosion, creeper");
                    return true;
                }
                List<Color> couleurs = new ArrayList<>();
                for (String c : (a.length >= 4 ? a[3] : "or,rouge").split(",")) {
                    Color col = COULEURS.get(c.toLowerCase(Locale.ROOT));
                    if (col == null) {
                        s.sendMessage("§cCouleur « " + c + " » inconnue. Couleurs : " + String.join(", ", COULEURS.keySet()));
                        return true;
                    }
                    couleurs.add(col);
                }
                Double p = a.length >= 5 ? nombre(s, a[4]) : Double.valueOf(2);
                if (p == null) return true;
                for (Appareil x : cible(s, a[1])) feu(x, forme, couleurs, (int) Math.max(1, Math.min(3, p)));
            }
            default -> aide(s);
        }
        return true;
    }

    private void enregistrer(CommandSender s, String sous, String[] a) {
        if (!(s instanceof Player j) || a.length < 2) {
            s.sendMessage(sous.equals("point")
                    ? "§c/pyro point <nom> [groupe] §7(en jeu, à l'endroit du tir)"
                    : "§c/pyro ajouter <nom> [groupe] §7(en jeu, en visant un lance-flammes, un canon à CO2 ou une machine à fumée)");
            return;
        }
        Appareil x = new Appareil();
        x.nom = a[1];
        x.groupe = a.length >= 3 ? a[2] : "";
        if (sous.equals("point")) {
            Location l = j.getLocation().getBlock().getLocation().add(0.5, 0, 0.5);
            x.type = Type.POINT;
            x.monde = l.getWorld().getName();
            x.x = l.getX();
            x.y = l.getY();
            x.z = l.getZ();
            x.lacet = j.getLocation().getYaw();
        } else {
            Block b = j.getTargetBlockExact(32);
            Location visee = b != null ? b.getLocation().add(0.5, 0.5, 0.5) : j.getEyeLocation();
            Entity choix = null;
            double meilleur = 9;
            for (Entity e : visee.getWorld().getNearbyEntities(visee, 2.5, 2.5, 2.5, en -> en instanceof ItemDisplay)) {
                String m = modele(e);
                if (!(m.equals("lance_flammes") || m.equals("canon_co2") || m.equals("machine_fumee"))) continue;
                double d = e.getLocation().distanceSquared(visee);
                if (d < meilleur) {
                    meilleur = d;
                    choix = e;
                }
            }
            if (choix == null) {
                s.sendMessage("§cAucun lance-flammes, canon à CO2 ou machine à fumée près du bloc visé.");
                return;
            }
            String m = modele(choix);
            x.type = m.equals("lance_flammes") ? Type.FLAMMES : m.equals("canon_co2") ? Type.CO2 : Type.FUMEE;
            Location l = choix.getLocation();
            x.monde = l.getWorld().getName();
            x.x = l.getX();
            x.y = l.getY();
            x.z = l.getZ();
            x.lacet = l.getYaw() + 180; // les objets sont retournés au rendu : leur avant est à lacet + 180
        }
        appareils.put(x.nom, x);
        sauver();
        s.sendMessage("§aAppareil « " + x.nom + " » (" + x.type.name().toLowerCase(Locale.ROOT) + ") enregistré. "
                + "§7Essaie §e/pyro " + switch (x.type) {
                    case FLAMMES -> "flamme";
                    case CO2 -> "co2";
                    case FUMEE -> "fumee";
                    case POINT -> "feu";
                } + " " + x.nom + (x.type == Type.POINT ? " grosse_boule or,rouge" : ""));
    }

    private void aide(CommandSender s) {
        s.sendMessage("§6WzPyro §7— effets sans danger ; cible = nom, groupe ou « tout »");
        s.sendMessage("§e/pyro ajouter <nom> [groupe] §7: en visant un lance-flammes, un canon à CO2 ou une machine à fumée");
        s.sendMessage("§e/pyro point <nom> [groupe] §7: point de tir à ta position (feux d'artifice, confettis…)");
        s.sendMessage("§e/pyro flamme <cible> [ticks] [hauteur] §7| §eco2 <cible> [ticks] [hauteur] §7| §eetincelles <cible> [ticks] [hauteur]");
        s.sendMessage("§e/pyro fumee <cible> [ticks] [couleur] §7| §econfettis <cible> [ticks] [hauteur]");
        s.sendMessage("§e/pyro feu <cible> <forme> [couleurs] [puissance] §7| §estop <cible> §7| §eliste §7| §eretirer <nom> §7| §egroupe <cible> <groupe>");
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> c = new ArrayList<>();
        if (a.length == 1) {
            c.addAll(List.of("aide", "ajouter", "point", "retirer", "groupe", "liste", "flamme", "co2", "fumee",
                    "etincelles", "confettis", "feu", "stop"));
        } else if (a.length == 2 && !List.of("ajouter", "point", "liste").contains(a[0].toLowerCase(Locale.ROOT))) {
            TreeSet<String> n = new TreeSet<>(appareils.keySet());
            for (Appareil x : appareils.values()) if (!x.groupe.isEmpty()) n.add(x.groupe);
            n.add("tout");
            c.addAll(n);
        } else if (a.length == 3 && a[0].equalsIgnoreCase("feu")) {
            c.addAll(List.of("boule", "grosse_boule", "etoile", "explosion", "creeper"));
        } else if (a.length == 4 && a[0].equalsIgnoreCase("fumee")) {
            c.addAll(COULEURS.keySet());
        } else if (a.length == 4 && a[0].equalsIgnoreCase("feu")) {
            c.addAll(COULEURS.keySet());
        }
        String debut = a[a.length - 1].toLowerCase(Locale.ROOT);
        c.removeIf(x -> !x.toLowerCase(Locale.ROOT).startsWith(debut));
        return c;
    }
}
