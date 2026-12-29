package fr.wozorfoz.facade;

import org.bukkit.FluidCollisionMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.util.RayTraceResult;
import org.bukkit.util.Vector;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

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

    private static Spot spot(Location o, String nom, String groupe, int x, int y, int k, int cote, double[] but, String couleur) {
        Spot s = new Spot();
        s.nom = nom + (cote < 0 ? "_n" : "_s");
        s.groupe = groupe;
        s.monde = o.getWorld().getName();
        s.x = o.getBlockX() + x;
        s.y = o.getBlockY() + y;
        s.z = o.getBlockZ() + (cote < 0 ? 26 - k : 25 + k);
        // but : {x, y, écart à l'axe}
        s.but = new Vector(o.getX() + but[0] + .5, o.getY() + but[1] + .5, o.getZ() + 26 + cote * but[2]);
        s.couleur = couleur;
        return s;
    }

    static List<Spot> spots(Location o) {
        List<Spot> l = new ArrayList<>();
        int[] k = {12, 17, 23, 28, 33};
        for (int c : new int[]{-1, 1}) {
            // au sol, droit devant la façade, tous parallèles
            for (int i = 0; i < k.length; i++)
                l.add(spot(o, "facade" + (i + 1), "facade", -42, 1, k[i], c, new double[]{-28, 14, k[i] - .5}, i % 2 == 0 ? "blanc" : "orange"));
            // sur les toits plats, vers la coupole
            l.add(spot(o, "coupole_o", "coupole", 24, 22, 19, c, new double[]{38, 50, 6}, "blanc"));
            l.add(spot(o, "coupole_e", "coupole", 75, 22, 19, c, new double[]{61, 50, 6}, "blanc"));
        }
        return l;
    }

    /** Éclairage de la façade et de la coupole : des points posés juste devant la pierre, trouvés en lançant des rayons, plus forts en bas. */
    static Map<Location, Integer> fond(Location o) {
        Map<Location, Integer> l = new LinkedHashMap<>();
        for (int[] h : new int[][]{{3, 13}, {9, 12}, {15, 12}, {21, 11}, {28, 11}, {34, 10}, {40, 9}})
            for (int i = -6; i <= 6; i++)
                toucher(l, new Location(o.getWorld(), o.getX() - 35.5, o.getY() + h[0] + .5, o.getZ() + 26 + 34 * i / 6.0), new Vector(1, 0, 0), 26, h[1]);
        for (int i = 0; i < 12; i++) {
            double t = Math.PI * 2 * (i + .5) / 12;
            Vector v = new Vector(Math.cos(t), 0, Math.sin(t));
            for (double h : new double[]{47, 58, 66, 76})
                if (h < 70 || i % 3 == 0)
                    toucher(l, new Location(o.getWorld(), o.getX() + 50 + 22 * v.getX(), o.getY() + h, o.getZ() + 26 + 22 * v.getZ()), v.clone().multiply(-1), 21, 11);
        }
        return l;
    }

    private static void toucher(Map<Location, Integer> l, Location de, Vector v, double loin, int niveau) {
        RayTraceResult r = de.getWorld().rayTraceBlocks(de, v, loin, FluidCollisionMode.NEVER, true);
        if (r == null || r.getHitBlock() == null || r.getHitBlockFace() == null) return;
        Block b = r.getHitBlock().getRelative(r.getHitBlockFace());
        if (b.getType().isAir()) l.merge(b.getLocation(), niveau, Math::max);
    }
}
