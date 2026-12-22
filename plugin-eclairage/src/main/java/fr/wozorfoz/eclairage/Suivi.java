package fr.wozorfoz.eclairage;

import org.bukkit.Bukkit;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.block.Block;
import org.bukkit.block.data.type.Light;
import org.bukkit.entity.BlockDisplay;
import org.bukkit.entity.Display;
import org.bukkit.entity.Entity;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.util.Transformation;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * Une ou plusieurs poursuites qui suivent un joueur : un faisceau très léger par projecteur et une seule lumière,
 * posée à hauteur de tête, qui ne change de place que lorsque le joueur change de bloc.
 */
final class Suivi {
    private static final int PAS = 2;               // ticks entre deux visées ; le jeu lisse entre les deux
    private static final double PORTEE = 96;

    final UUID joueur;
    final String nomJoueur;
    final List<Zone> zones;
    private final List<Projecteur> projecteurs = new ArrayList<>();
    private Block lumiere;                          // bloc posé par ce suivi (jamais celui d'une autre zone)
    private int niveauPose;
    private BlockDisplay tache;                     // rond de lumière au sol, sous le joueur

    private static final class Projecteur {
        Zone zone;
        Location pivot;                             // axe du corps, à hauteur de l'optique
        float avant;                                // lacet de l'avant du modèle
        BlockDisplay faisceau;
        final List<ItemDisplay> corps = new ArrayList<>();
        final List<Transformation> repos = new ArrayList<>();
    }

    Suivi(Player p, List<Zone> zones) {
        joueur = p.getUniqueId();
        nomJoueur = p.getName();
        this.zones = zones;
    }

    private Projecteur preparer(Zone z) {
        if (!(Bukkit.getEntity(z.optique) instanceof ItemDisplay o)) return null;
        Projecteur q = new Projecteur();
        q.zone = z;
        Location l = o.getLocation();
        q.avant = l.getYaw() + 180;
        float k = o.getTransformation().getScale().y;
        q.pivot = l.clone().add(0, 10.5 / 16 * k, 0);
        q.pivot.setPitch(0);
        for (Entity e : o.getNearbyEntities(0.1, 0.1, 0.1))
            if (e instanceof ItemDisplay d && e.getScoreboardTags().contains("wz_sc_poursuite")) q.corps.add(d);
        q.corps.add(o);
        for (ItemDisplay d : q.corps) q.repos.add(d.getTransformation());
        q.faisceau = l.getWorld().spawn(q.pivot, BlockDisplay.class, d -> {
            d.setPersistent(false);
            d.addScoreboardTag("wze_faisceau");
            d.setViewRange(3f);
        });
        return q;
    }

    /** Une étape. À appeler à chaque tick. */
    void tick(long t) {
        if (t % PAS != 0) return;
        Player p = Bukkit.getPlayer(joueur);
        int niveau = 0;
        for (Zone z : zones) niveau = Math.max(niveau, z.niveau);
        boolean visible = p != null && !p.isDead() && p.getGameMode() != GameMode.SPECTATOR && niveau > 0;
        boolean unFaisceau = false;
        for (Zone z : zones) {
            Projecteur q = trouver(z);
            if (q == null) continue;
            boolean v = visible && z.niveau > 0 && p.getWorld().equals(q.pivot.getWorld()) && p.getLocation().distance(q.pivot) < PORTEE;
            montrer(q, v);
            if (v) {
                unFaisceau = true;
                viser(q, p.getLocation().add(0, 1.1, 0));
            }
        }
        tacher(unFaisceau ? p : null, niveau);
        eclairer(unFaisceau ? p.getLocation().getBlock().getRelative(0, 1, 0) : null, niveau);
    }

    private Projecteur trouver(Zone z) {
        for (Projecteur q : projecteurs) if (q.zone == z) {
            if (q.faisceau.isValid()) return q;
            projecteurs.remove(q);                  // zone déchargée puis rechargée : on recommence
            break;
        }
        Projecteur q = preparer(z);
        if (q != null) projecteurs.add(q);
        return q;
    }

    private void montrer(Projecteur q, boolean v) {
        Material m = v ? Material.LIGHT_GRAY_STAINED_GLASS_PANE : Material.AIR;
        if (q.faisceau.getBlock().getMaterial() != m)
            // cet état de vitre est redessiné par le resource pack en faisceau très pâle
            q.faisceau.setBlock(v ? Bukkit.createBlockData(m, "[waterlogged=true]") : m.createBlockData());
        if (v) {
            Display.Brightness b = new Display.Brightness(q.zone.niveau, q.zone.niveau);
            if (!b.equals(q.faisceau.getBrightness())) q.faisceau.setBrightness(b);
        }
    }

    private void viser(Projecteur q, Location but) {
        double dx = but.getX() - q.pivot.getX(), dy = but.getY() - q.pivot.getY(), dz = but.getZ() - q.pivot.getZ();
        double plat = Math.hypot(dx, dz), dist = Math.sqrt(plat * plat + dy * dy);
        if (dist < 1.5) return;
        float pan = (float) Math.IEEEremainder(Math.toDegrees(Math.atan2(-dx, dz)) - q.avant, 360);
        float el = (float) Math.toDegrees(Math.atan2(dy, plat));
        Quaternionf tour = new Quaternionf().rotateY((float) Math.toRadians(-pan));
        // modèle long de 2 blocs, large d'un bloc : la texture y dessine un cône doux qui s'éteint avant le joueur
        poser(q.faisceau, new Transformation(new Vector3f(), new Quaternionf(tour).rotateX((float) Math.toRadians(el)).rotateY((float) Math.PI),
                new Vector3f(2.6f, 2.6f, (float) dist / 2f), new Quaternionf()));
        for (int i = 0; i < q.corps.size(); i++) {
            ItemDisplay d = q.corps.get(i);
            Transformation r = q.repos.get(i);
            if (d.isValid()) poser(d, new Transformation(r.getTranslation(), new Quaternionf(tour).mul(r.getLeftRotation()), r.getScale(), r.getRightRotation()));
        }
    }

    private static void poser(Display d, Transformation t) {
        if (t.equals(d.getTransformation())) return;   // joueur immobile : rien à envoyer
        d.setInterpolationDelay(0);
        d.setInterpolationDuration(PAS + 1);
        d.setTransformation(t);
    }

    /** Le rond suit les pieds du joueur, mais reste au sol quand il saute. */
    private void tacher(Player p, int niveau) {
        Location sol = null;
        if (p != null) {
            var h = p.getWorld().rayTraceBlocks(p.getLocation().add(0, 0.3, 0), new org.bukkit.util.Vector(0, -1, 0), 6);
            if (h != null) sol = h.getHitPosition().toLocation(p.getWorld()).add(0, 0.02, 0);
        }
        if (sol == null) {
            if (tache != null) tache.remove();
            tache = null;
            return;
        }
        Display.Brightness b = new Display.Brightness(niveau, niveau);
        if (tache == null || !tache.isValid() || !tache.getWorld().equals(sol.getWorld())) {
            if (tache != null) tache.remove();
            tache = sol.getWorld().spawn(sol, BlockDisplay.class, d -> {
                d.setPersistent(false);
                d.addScoreboardTag("wze_faisceau");
                d.setViewRange(2f);
                d.setTeleportDuration(PAS + 1);
                d.setBrightness(b);
                // cet état de vitre est redessiné par le resource pack en rond de lumière
                d.setBlock(Bukkit.createBlockData(Material.BROWN_STAINED_GLASS_PANE, "[waterlogged=true]"));
                d.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(3.4f, 1, 3.4f), new Quaternionf()));
            });
            return;
        }
        if (tache.getLocation().distanceSquared(sol) > 1e-4) tache.teleport(sol);
        if (!b.equals(tache.getBrightness())) tache.setBrightness(b);
    }

    private void eclairer(Block b, int niveau) {
        if (lumiere != null && (!lumiere.equals(b) || niveau != niveauPose)) {
            if (lumiere.getType() == Material.LIGHT) lumiere.setType(Material.AIR, false);
            lumiere = null;
        }
        if (b == null || lumiere != null || !b.getType().isAir()) return;
        Light l = (Light) Material.LIGHT.createBlockData();
        l.setLevel(niveau);
        b.setBlockData(l, false);
        lumiere = b;
        niveauPose = niveau;
    }

    /** Retire faisceaux et lumière, remet les projecteurs dans leur position de pose. */
    void arreter() {
        eclairer(null, 0);
        tacher(null, 0);
        for (Projecteur q : projecteurs) {
            q.faisceau.remove();
            for (int i = 0; i < q.corps.size(); i++) if (q.corps.get(i).isValid()) poser(q.corps.get(i), q.repos.get(i));
        }
        projecteurs.clear();
        for (Zone z : zones) {
            int n = z.niveauStable();
            z.suivi = false;
            z.appliquer(n);
        }
    }
}
