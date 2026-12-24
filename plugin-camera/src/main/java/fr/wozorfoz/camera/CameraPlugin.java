package fr.wozorfoz.camera;

import org.bukkit.Bukkit;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.NamespacedKey;
import org.bukkit.World;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabExecutor;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Entity;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.Vector;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;

/**
 * Caméras du direct : un « caméraman » (un compte en spectateur, filmé par OBS ou partagé sur Discord) voit à travers
 * une caméra invisible que la régie déplace : plans fixes, coupes franches, travellings et orbites fluides.
 * Toutes les commandes passent aussi par le Séquenceur, pour une réalisation calée sur la musique.
 *
 * Fluidité : la caméra est une entité d'affichage déplacée à chaque tick avec une interpolation côté client.
 */
public final class CameraPlugin extends JavaPlugin implements TabExecutor, Listener {

    /** Un mouvement en cours : de « de » vers « vers », ou une orbite autour d'un centre. */
    static final class Mouvement {
        Location de, vers, centre;
        long t0, duree;
        double rayon, hauteur, angle0;
        int sens = 1;
        boolean orbite, lisse = true;
        UUID piste;            // joueur suivi des yeux (orateur, chanteur)
        boolean fixe;          // true : la caméra reste au plan et tourne seulement ; false : elle accompagne
        Vector ecart;          // accompagnement : écart caméra - joueur gardé constant
    }

    static final class Canal {
        final String nom;
        UUID operateur, camera, suivi;
        Mouvement mvt;
        Canal(String nom) { this.nom = nom; }
    }

    /** Ticks sur lesquels le jeu du caméraman lisse chaque déplacement : absorbe les petits retards du réseau. */
    private static final int INTERPOLATION = 3;

    private final Map<String, Location> plans = new LinkedHashMap<>();
    private final Map<String, Canal> canaux = new LinkedHashMap<>();
    private NamespacedKey cle;
    private File fichier;
    private long tick;

    @Override
    public void onEnable() {
        cle = new NamespacedKey(this, "camera");
        fichier = new File(getDataFolder(), "plans.yml");
        getDataFolder().mkdirs();
        charger();
        for (World w : Bukkit.getWorlds())
            for (Entity e : w.getEntitiesByClass(ItemDisplay.class))
                if (e.getPersistentDataContainer().has(cle, PersistentDataType.BYTE)) e.remove();
        var c = getCommand("camera");
        if (c != null) { c.setExecutor(this); c.setTabCompleter(this); }
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getScheduler().runTaskTimer(this, this::boucle, 1L, 1L);
    }

    @Override
    public void onDisable() {
        for (Canal k : canaux.values()) {
            Entity e = k.camera == null ? null : Bukkit.getEntity(k.camera);
            if (e != null) e.remove();
        }
    }

    @EventHandler
    public void quitter(PlayerQuitEvent e) {
        for (Canal k : canaux.values()) if (e.getPlayer().getUniqueId().equals(k.operateur)) k.operateur = null;
    }

    // ---------------------------------------------------------------- plans

    private void charger() {
        plans.clear();
        if (!fichier.exists()) return;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(fichier);
        for (String n : y.getKeys(false)) {
            ConfigurationSection s = y.getConfigurationSection(n);
            World w = s == null ? null : Bukkit.getWorld(s.getString("monde", ""));
            if (w == null) continue;
            plans.put(n, new Location(w, s.getDouble("x"), s.getDouble("y"), s.getDouble("z"),
                    (float) s.getDouble("lacet"), (float) s.getDouble("tangage")));
        }
    }

    private void sauver() {
        YamlConfiguration y = new YamlConfiguration();
        for (var en : plans.entrySet()) {
            Location l = en.getValue();
            ConfigurationSection s = y.createSection(en.getKey());
            s.set("monde", l.getWorld().getName());
            s.set("x", l.getX()); s.set("y", l.getY()); s.set("z", l.getZ());
            s.set("lacet", l.getYaw()); s.set("tangage", l.getPitch());
        }
        try { y.save(fichier); } catch (IOException e) { getLogger().warning("plans.yml : " + e.getMessage()); }
    }

    // ---------------------------------------------------------------- caméra et opérateur

    private ItemDisplay camera(Canal k, Location ou) {
        Entity e = k.camera == null ? null : Bukkit.getEntity(k.camera);
        if (e instanceof ItemDisplay d && d.isValid()) return d;
        ItemDisplay d = ou.getWorld().spawn(ou, ItemDisplay.class, x -> {
            x.setPersistent(false);
            x.setTeleportDuration(INTERPOLATION);
            x.getPersistentDataContainer().set(cle, PersistentDataType.BYTE, (byte) 1);
        });
        k.camera = d.getUniqueId();
        return d;
    }

    /** Garde l'opérateur accroché à sa caméra (ou au joueur suivi). */
    private void accrocher(Canal k) {
        Player p = k.operateur == null ? null : Bukkit.getPlayer(k.operateur);
        if (p == null) return;
        if (p.getGameMode() != GameMode.SPECTATOR) p.setGameMode(GameMode.SPECTATOR);
        Entity cible = k.suivi != null ? Bukkit.getPlayer(k.suivi) : (k.camera == null ? null : Bukkit.getEntity(k.camera));
        if (cible == null) return;
        if (!cible.getWorld().equals(p.getWorld()) || p.getLocation().distanceSquared(cible.getLocation()) > 64 * 64) p.teleport(cible.getLocation());
        if (p.getSpectatorTarget() != cible) p.setSpectatorTarget(cible);
    }

    private static double lisser(double f) {
        return f * f * (3 - 2 * f);
    }

    private static float angle(float a, float b, double f) {
        float d = ((b - a) % 360 + 540) % 360 - 180;
        return (float) (a + d * f);
    }

    private static Location viser(Location depuis, Location vers) {
        Location l = depuis.clone();
        Vector v = vers.toVector().subtract(depuis.toVector());
        l.setDirection(v);
        return l;
    }

    // ---------------------------------------------------------------- déplacement précis

    private java.lang.reflect.Method poignee, auSol, setAuSol, positionPrecise;
    private boolean precis = true;

    /**
     * Déplace la caméra en envoyant l'angle exact. Pour un petit déplacement, le jeu arrondit l'angle à 1/256 de tour
     * (1,4°) : l'image tremble dès que la caméra tourne. Demander une position précise, ou changer l'état « au sol »,
     * oblige le serveur à envoyer la position complète, sans arrondi.
     */
    private void deplacer(ItemDisplay cam, Location l) {
        cam.teleport(l);
        if (!precis) return;
        try {
            if (poignee == null) {
                poignee = cam.getClass().getMethod("getHandle");
                Class<?> c = Class.forName("net.minecraft.world.entity.Entity");
                auSol = c.getMethod("onGround");
                setAuSol = c.getMethod("setOnGround", boolean.class);
                try { positionPrecise = c.getMethod("setRequiresPrecisePosition", boolean.class); } catch (NoSuchMethodException ancien) { positionPrecise = null; }
            }
            Object h = poignee.invoke(cam);
            if (positionPrecise != null) positionPrecise.invoke(h, true);
            setAuSol.invoke(h, !(boolean) auSol.invoke(h));
        } catch (ReflectiveOperationException | RuntimeException e) {
            precis = false;
            getLogger().warning("Angles précis indisponibles, les orbites trembleront : " + e);
        }
    }

    /** Ticks pour rejoindre l'orbite et prendre de la vitesse. */
    private static final int ELAN = 40;

    /** Temps écoulé sur l'orbite, avec une accélération progressive au départ. */
    private static double elan(double t) {
        return t < ELAN ? t * t / (2 * ELAN) : t - ELAN / 2.0;
    }

    private void boucle() {
        tick++;
        for (Canal k : canaux.values()) {
            if (tick % 20 == 0) accrocher(k);
            Mouvement m = k.mvt;
            if (m == null || k.camera == null || !(Bukkit.getEntity(k.camera) instanceof ItemDisplay cam)) continue;
            double f = m.duree <= 0 ? 1 : Math.min(1, (double) (tick - m.t0) / m.duree);
            Location l;
            if (m.piste != null) {
                Player j = Bukkit.getPlayer(m.piste);
                if (j == null || !j.getWorld().equals(cam.getWorld())) continue;
                Location cible = j.getEyeLocation();
                Location ici = cam.getLocation();
                double lissage = getConfig().getDouble("pistage-lissage", 0.12);
                Location pos = m.fixe ? m.de.clone() : ici.clone().add(cible.toVector().add(m.ecart).subtract(ici.toVector()).multiply(lissage));
                Location voulu = viser(pos, cible);
                pos.setYaw(angle(ici.getYaw(), voulu.getYaw(), lissage * 1.5));
                pos.setPitch((float) (ici.getPitch() + (voulu.getPitch() - ici.getPitch()) * lissage * 1.5));
                l = pos;
            } else if (m.orbite) {
                double a = m.angle0 + m.sens * 2 * Math.PI * elan(tick - m.t0) / Math.max(1, m.duree);
                l = m.centre.clone().add(Math.cos(a) * m.rayon, m.hauteur, Math.sin(a) * m.rayon);
                l = viser(l, m.centre);
                if (m.de != null && tick - m.t0 < ELAN) {   // rejoint l'orbite en douceur depuis le plan précédent
                    double g = lisser((double) (tick - m.t0) / ELAN);
                    Location d = m.de.clone().add(l.toVector().subtract(m.de.toVector()).multiply(g));
                    d.setYaw(angle(m.de.getYaw(), l.getYaw(), g));
                    d.setPitch((float) (m.de.getPitch() + (l.getPitch() - m.de.getPitch()) * g));
                    l = d;
                }
            } else {
                double g = m.lisse ? lisser(f) : f;
                l = m.de.clone().add(m.vers.clone().subtract(m.de).toVector().multiply(g));
                l.setYaw(angle(m.de.getYaw(), m.vers.getYaw(), g));
                l.setPitch((float) (m.de.getPitch() + (m.vers.getPitch() - m.de.getPitch()) * g));
                if (f >= 1) k.mvt = null;
            }
            deplacer(cam, l);
        }
    }

    // ---------------------------------------------------------------- commandes

    private Canal canal(String n) {
        return canaux.computeIfAbsent(n.toLowerCase(Locale.ROOT), Canal::new);
    }

    private Location plan(CommandSender s, String n) {
        Location l = plans.get(n);
        if (l == null) s.sendMessage("§cPlan « " + n + " » inconnu. §7/camera plans");
        return l;
    }

    private static int entier(String v, int def) {
        try { return Integer.parseInt(v); } catch (RuntimeException e) { return def; }
    }

    @Override
    public boolean onCommand(CommandSender s, Command cmd, String label, String[] a) {
        String sous = a.length == 0 ? "aide" : a[0].toLowerCase(Locale.ROOT);
        if (sous.equals("scene-preparer")) return true;
        if (sous.equals("scene-deplacer")) {
            Transfo t = Transfo.lire(a, 1);
            if (t == null) {
                s.sendMessage("§cArguments de déplacement invalides.");
                return true;
            }
            int n = 0;
            for (var en : plans.entrySet()) {
                if (!t.dans(en.getValue())) continue;
                en.setValue(t.location(en.getValue()));
                n++;
            }
            sauver();
            s.sendMessage("§7WzCamera : " + n + " plan(s) recalé(s) (les plans hors de la scène ne bougent pas).");
            return true;
        }
        switch (sous) {
            case "plan" -> {               // /camera plan <nom> : enregistre ta position et ton regard
                if (!(s instanceof Player p) || a.length < 2) { s.sendMessage("§c/camera plan <nom> §7(en jeu, là où doit être la caméra)"); return true; }
                plans.put(a[1], p.getEyeLocation());
                sauver();
                s.sendMessage("§aPlan « " + a[1] + " » enregistré.");
            }
            case "supprimer" -> { if (a.length > 1 && plans.remove(a[1]) != null) { sauver(); s.sendMessage("§aPlan supprimé."); } }
            case "plans" -> s.sendMessage("§6Plans : §e" + String.join(", ", plans.keySet()));
            case "operateur" -> {          // /camera operateur <canal> <joueur>
                if (a.length < 3) { s.sendMessage("§c/camera operateur <canal> <joueur>"); return true; }
                Player p = Bukkit.getPlayerExact(a[2]);
                if (p == null) { s.sendMessage("§cJoueur introuvable."); return true; }
                Canal k = canal(a[1]);
                k.operateur = p.getUniqueId();
                k.suivi = null;
                camera(k, plans.isEmpty() ? p.getLocation() : plans.values().iterator().next());
                accrocher(k);
                s.sendMessage("§a" + p.getName() + " filme le canal « " + k.nom + " ». §7Conseil : F1 pour masquer l'interface.");
            }
            case "liberer" -> {
                if (a.length < 2) return true;
                Canal k = canaux.remove(a[1].toLowerCase(Locale.ROOT));
                if (k == null) return true;
                Player p = k.operateur == null ? null : Bukkit.getPlayer(k.operateur);
                if (p != null) p.setSpectatorTarget(null);
                Entity e = k.camera == null ? null : Bukkit.getEntity(k.camera);
                if (e != null) e.remove();
                s.sendMessage("§aCanal « " + a[1] + " » libéré.");
            }
            case "coupe" -> {              // /camera coupe <canal> <plan> : changement de plan sec
                if (a.length < 3) { s.sendMessage("§c/camera coupe <canal> <plan>"); return true; }
                Location l = plan(s, a[2]); if (l == null) return true;
                Canal k = canal(a[1]);
                k.suivi = null; k.mvt = null;
                ItemDisplay c = camera(k, l);
                c.setTeleportDuration(0);
                c.teleport(l);
                Bukkit.getScheduler().runTaskLater(this, () -> c.setTeleportDuration(INTERPOLATION), 2L);
                accrocher(k);
            }
            case "aller" -> {              // /camera aller <canal> <plan> <ticks> [lineaire] : travelling vers un plan
                if (a.length < 3) { s.sendMessage("§c/camera aller <canal> <plan> [ticks] [lineaire]"); return true; }
                Location l = plan(s, a[2]); if (l == null) return true;
                Canal k = canal(a[1]);
                k.suivi = null;
                ItemDisplay c = camera(k, l);
                Mouvement m = new Mouvement();
                m.de = c.getLocation(); m.vers = l; m.t0 = tick; m.duree = a.length > 3 ? entier(a[3], 80) : 80;
                m.lisse = !(a.length > 4 && a[4].equalsIgnoreCase("lineaire"));
                k.mvt = m;
                accrocher(k);
            }
            case "travelling" -> {         // /camera travelling <canal> <plan départ> <plan arrivée> <ticks>
                if (a.length < 5) { s.sendMessage("§c/camera travelling <canal> <départ> <arrivée> <ticks> [lineaire]"); return true; }
                Location d = plan(s, a[2]), v = plan(s, a[3]); if (d == null || v == null) return true;
                Canal k = canal(a[1]);
                k.suivi = null;
                ItemDisplay c = camera(k, d);
                c.setTeleportDuration(0); c.teleport(d);
                Bukkit.getScheduler().runTaskLater(this, () -> c.setTeleportDuration(INTERPOLATION), 2L);
                Mouvement m = new Mouvement();
                m.de = d; m.vers = v; m.t0 = tick + 1; m.duree = entier(a[4], 100);
                m.lisse = !(a.length > 5 && a[5].equalsIgnoreCase("lineaire"));
                k.mvt = m;
                accrocher(k);
            }
            case "orbite" -> {             // /camera orbite <canal> <plan centre> <rayon> <hauteur> <ticks par tour> [inverse]
                if (a.length < 6) { s.sendMessage("§c/camera orbite <canal> <plan centre> <rayon> <hauteur> <ticks par tour> [inverse]"); return true; }
                Location ctr = plan(s, a[2]); if (ctr == null) return true;
                Canal k = canal(a[1]);
                k.suivi = null;
                Mouvement m = new Mouvement();
                m.orbite = true; m.centre = ctr; m.rayon = Double.parseDouble(a[3]); m.hauteur = Double.parseDouble(a[4]);
                m.duree = entier(a[5], 400); m.t0 = tick; m.sens = a.length > 6 && a[6].equalsIgnoreCase("inverse") ? -1 : 1;
                boolean neuve = k.camera == null || !(Bukkit.getEntity(k.camera) instanceof ItemDisplay);
                ItemDisplay c = camera(k, ctr);
                if (!neuve && c.getWorld().equals(ctr.getWorld())) m.de = c.getLocation();
                Vector r = c.getLocation().toVector().subtract(ctr.toVector());
                m.angle0 = Math.atan2(r.getZ(), r.getX());
                k.mvt = m;
                accrocher(k);
            }
            case "suivre" -> {             // /camera suivre <canal> <joueur> : vue à la première personne d'un joueur (le DJ, un orateur)
                if (a.length < 3) { s.sendMessage("§c/camera suivre <canal> <joueur>"); return true; }
                Player j = Bukkit.getPlayerExact(a[2]);
                if (j == null) { s.sendMessage("§cJoueur introuvable."); return true; }
                Canal k = canal(a[1]);
                k.suivi = j.getUniqueId(); k.mvt = null;
                accrocher(k);
            }
            case "pister" -> {             // /camera pister <canal> <joueur> [plan] : garde un joueur dans le cadre
                if (a.length < 3) { s.sendMessage("§c/camera pister <canal> <joueur> [plan] §7(avec un plan : la caméra reste au plan et tourne)"); return true; }
                Player j = Bukkit.getPlayerExact(a[2]);
                if (j == null) { s.sendMessage("§cJoueur introuvable."); return true; }
                Canal k = canal(a[1]);
                k.suivi = null;
                Mouvement m = new Mouvement();
                m.piste = j.getUniqueId();
                Location depart;
                if (a.length > 3) {
                    depart = plan(s, a[3]); if (depart == null) return true;
                    m.fixe = true; m.de = depart;
                } else {
                    depart = camera(k, j.getEyeLocation()).getLocation();
                    m.ecart = depart.toVector().subtract(j.getEyeLocation().toVector());
                    if (m.ecart.lengthSquared() < 4) m.ecart = new Vector(0, 2, -8);
                }
                ItemDisplay c = camera(k, depart);
                if (m.fixe) { c.setTeleportDuration(0); c.teleport(viser(depart, j.getEyeLocation())); Bukkit.getScheduler().runTaskLater(this, () -> c.setTeleportDuration(INTERPOLATION), 2L); }
                k.mvt = m;
                accrocher(k);
            }
            case "stop" -> { if (a.length > 1) { Canal k = canaux.get(a[1].toLowerCase(Locale.ROOT)); if (k != null) k.mvt = null; } }
            case "liste" -> {
                for (Canal k : canaux.values()) {
                    Player p = k.operateur == null ? null : Bukkit.getPlayer(k.operateur);
                    s.sendMessage("§e" + k.nom + " §7: " + (p == null ? "sans opérateur" : p.getName()) + (k.mvt != null ? " (en mouvement)" : ""));
                }
            }
            default -> {
                s.sendMessage("§6WzCamera §7— caméras du direct");
                s.sendMessage("§e/camera plan <nom> §7: enregistre ta position et ton regard comme plan | §eplans §7| §esupprimer <nom>");
                s.sendMessage("§e/camera operateur <canal> <joueur> §7: ce joueur (en spectateur) filme le canal | §eliberer <canal>");
                s.sendMessage("§e/camera coupe <canal> <plan> §7| §ealler <canal> <plan> [ticks] §7| §etravelling <canal> <a> <b> <ticks>");
                s.sendMessage("§e/camera pister <canal> <joueur> [plan] §7: garde un joueur dans le cadre (depuis un plan fixe, ou en l'accompagnant)");
                s.sendMessage("§e/camera orbite <canal> <centre> <rayon> <hauteur> <ticks/tour> [inverse] §7| §esuivre <canal> <joueur> §7| §estop <canal> §7| §eliste");
            }
        }
        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender s, Command cmd, String label, String[] a) {
        List<String> c = new ArrayList<>();
        if (a.length == 1) c.addAll(List.of("plan", "plans", "supprimer", "operateur", "liberer", "coupe", "aller", "travelling", "orbite", "suivre", "pister", "stop", "liste"));
        else if (a.length == 2 && !List.of("plan", "plans", "supprimer").contains(a[0])) { c.addAll(canaux.keySet()); if (c.isEmpty()) c.add("cam1"); }
        else if (a.length == 2 && a[0].equals("supprimer")) c.addAll(plans.keySet());
        else if (a.length == 3 && List.of("coupe", "aller", "travelling", "orbite").contains(a[0])) c.addAll(plans.keySet());
        else if (a.length == 3 && List.of("operateur", "suivre", "pister").contains(a[0])) Bukkit.getOnlinePlayers().forEach(p -> c.add(p.getName()));
        else if (a.length == 4 && a[0].equals("pister")) c.addAll(plans.keySet());
        else if (a.length == 4 && a[0].equals("travelling")) c.addAll(plans.keySet());
        String d = a[a.length - 1].toLowerCase(Locale.ROOT);
        c.removeIf(x -> !x.toLowerCase(Locale.ROOT).startsWith(d));
        return c;
    }
}
