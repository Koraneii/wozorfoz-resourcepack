package fr.wozorfoz.facade;

import org.bukkit.FluidCollisionMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.util.RayTraceResult;
import org.bukkit.util.Vector;

import java.util.ArrayList;
import java.util.List;

/**
 * Réglage tout prêt pour le hall des événements. Les coordonnées sont celles du plan : x vers l'est depuis le début de la
 * nef, y = 0 au sol, z = 25,5 dans l'axe. La rosace de la façade sert à retrouver le bâtiment dans le monde.
 */
final class Hall {
    private static final int RX = -19, RY = 15, RZ = 25;   // moyeu brun de la rosace (2 x 2), à l'ouest

    private static boolean rosace(World w, int x, int y, int z) {
        for (int i = 0; i < 2; i++)
            for (int k = 0; k < 2; k++)
                if (w.getBlockAt(x, y + i, z + k).getType() != Material.BROWN_TERRACOTTA) return false;
        for (int k = 0; k < 2; k++)
            if (w.getBlockAt(x, y - 4, z + k).getType() != Material.ORANGE_STAINED_GLASS_PANE
                    || w.getBlockAt(x, y + 5, z + k).getType() != Material.ORANGE_STAINED_GLASS_PANE) return false;
        return true;
    }

    /** Origine du plan dans le monde, cherchée autour du joueur (façade tournée vers l'ouest, comme au collage). */
    static Location trouver(Location j) {
        World w = j.getWorld();
        int px = j.getBlockX(), py = j.getBlockY(), pz = j.getBlockZ();
        for (int r = 0; r <= 48; r++)
            for (int dx = -r; dx <= r; dx++)
                for (int dz = -r; dz <= r; dz++) {
                    if (Math.max(Math.abs(dx), Math.abs(dz)) != r) continue;
                    for (int y = py + 6; y <= py + 22; y++)
                        if (w.getBlockAt(px + dx, y, pz + dz).getType() == Material.BROWN_TERRACOTTA && rosace(w, px + dx, y, pz + dz))
                            return new Location(w, px + dx - RX, y - RY, pz + dz - RZ);
                }
        return null;
    }

    private static Spot spot(Location o, String nom, String groupe, int x, int y, double k, int cote, double[] a, double[] b, double periode, double decalage, String couleur) {
        Spot s = new Spot();
        s.nom = nom + (cote < 0 ? "_n" : "_s");
        s.groupe = groupe;
        s.monde = o.getWorld().getName();
        s.x = o.getBlockX() + x;
        s.y = o.getBlockY() + y;
        s.z = o.getBlockZ() + (int) (cote < 0 ? 26 - k : 25 + k);
        s.a = point(o, a, cote);
        s.b = point(o, b, cote);
        s.periode = periode;
        s.decalage = decalage;
        s.couleur = couleur;
        return s;
    }

    /** {x, y, écart à l'axe} ; un écart négatif vise l'autre moitié de la façade. */
    private static Vector point(Location o, double[] p, int cote) {
        return new Vector(o.getX() + p[0] + .5, o.getY() + p[1] + .5, o.getZ() + 26 + cote * p[2]);
    }

    static List<Spot> spots(Location o) {
        List<Spot> l = new ArrayList<>();
        for (int c : new int[]{-1, 1}) {
            // au sol, devant la façade, du centre vers les bords
            l.add(spot(o, "arche", "facade", -42, 1, 12, c, new double[]{-24, 6, 10}, new double[]{-25, 37, 2}, 14, 0, "blanc"));
            l.add(spot(o, "fronton", "facade", -42, 1, 17, c, new double[]{-22, 8, 15}, new double[]{-26, 31, 8}, 17, .12, "orange"));
            l.add(spot(o, "colonnade", "facade", -42, 1, 23, c, new double[]{-22, 6, 25}, new double[]{-22, 20, 13}, 15, .25, "blanc"));
            l.add(spot(o, "pavillon", "facade", -42, 1, 33, c, new double[]{-26, 5, 35}, new double[]{-19, 37, 31}, 18, .38, "orange"));
            l.add(spot(o, "ciel", "ciel", -42, 1, 38, c, new double[]{-10, 60, 30}, new double[]{-10, 90, -25}, 24, 0, "blanc"));
            // sur les toits plats, vers la coupole
            l.add(spot(o, "coupole_o", "coupole", 24, 22, 19, c, new double[]{36, 46, 6}, new double[]{41, 66, 4}, 16, 0, "blanc"));
            l.add(spot(o, "coupole_e", "coupole", 75, 22, 19, c, new double[]{63, 46, 6}, new double[]{58, 66, 4}, 16, .5, "orange"));
        }
        return l;
    }

    /** Lumière de fond : des points posés juste devant la façade et autour du tambour, trouvés en lançant des rayons. */
    static List<Location> fond(Location o) {
        List<Location> l = new ArrayList<>();
        for (double[] h : new double[][]{{4, 34}, {13, 34}, {21, 34}, {31, 10}, {38, 5}})
            for (double k = -h[1]; k <= h[1] + .1; k += h[1] < 8 ? 10 : h[1] / Math.ceil(h[1] / 8))
                toucher(l, new Location(o.getWorld(), o.getX() - 35.5, o.getY() + h[0] + .5, o.getZ() + 26 + k), new Vector(1, 0, 0), 24);
        for (int i = 0; i < 10; i++) {
            double t = Math.PI * 2 * (i + .5) / 10;
            Vector v = new Vector(Math.cos(t), 0, Math.sin(t));
            for (double h : new double[]{47, 58})
                toucher(l, new Location(o.getWorld(), o.getX() + 50 + 22 * v.getX(), o.getY() + h, o.getZ() + 26 + 22 * v.getZ()), v.clone().multiply(-1), 14);
        }
        return l;
    }

    private static void toucher(List<Location> l, Location de, Vector v, double loin) {
        RayTraceResult r = de.getWorld().rayTraceBlocks(de, v, loin, FluidCollisionMode.NEVER, true);
        if (r == null || r.getHitBlock() == null || r.getHitBlockFace() == null) return;
        Block b = r.getHitBlock().getRelative(r.getHitBlockFace());
        if (b.getType().isAir() && !l.contains(b.getLocation())) l.add(b.getLocation());
    }
}
