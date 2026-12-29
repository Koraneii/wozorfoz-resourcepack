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

    /** Spot à `k` blocs de l'axe (au demi-bloc près) ; il vise {x, y, écart à l'axe}. */
    private static Spot spot(Location o, String nom, String groupe, double x, double y, double k, int cote, double[] but, String couleur, double taille, double longueur) {
        Spot s = new Spot();
        s.nom = nom + (cote < 0 ? "_n" : "_s");
        s.groupe = groupe;
        s.monde = o.getWorld().getName();
        s.x = o.getX() + x;
        s.y = o.getY() + y;
        s.z = o.getZ() + 26 + cote * k;
        s.but = new Vector(o.getX() + but[0], o.getY() + but[1], o.getZ() + 26 + cote * but[2]);
        s.couleur = couleur;
        s.taille = (float) taille;
        s.longueur = longueur;
        return s;
    }

    /** Colonnes de la façade : écart à l'axe et position du spot, à un bloc du socle. */
    private static final double[][] COLONNES = {{10, -31.5}, {14, -24.5}, {19, -24.5}, {24, -24.5}, {28, -28.5}, {34, -28.5}};
    /** Entre les colonnes : devant les baies. */
    private static final double[][] BAIES = {{16.5, -20.5}, {21.5, -20.5}, {31, -26.5}};

    static List<Spot> spots(Location o) {
        List<Spot> l = new ArrayList<>();
        for (int c : new int[]{-1, 1}) {
            int i = 1;
            for (double[] p : COLONNES)
                l.add(spot(o, "colonne" + i++, "facade", p[1], 1, p[0], c, new double[]{p[1] + 1.2, 16, p[0]}, "blanc", 1, p[0] == 10 ? 9 : 7));
            i = 1;
            for (double[] p : BAIES)
                l.add(spot(o, "baie" + i++, "facade", p[1], 1, p[0], c, new double[]{p[1] + 1.2, 16, p[0]}, "orange", 1, 6));
            // sur les toits plats, vers la coupole
            l.add(spot(o, "coupole_o", "coupole", 24.5, 22, 18.5, c, new double[]{38.5, 50.5, 6}, "blanc", 1.2, 9));
            l.add(spot(o, "coupole_e", "coupole", 75.5, 22, 18.5, c, new double[]{61.5, 50.5, 6}, "blanc", 1.2, 9));
        }
        return l;
    }

    /** Parvis : balises de l'allée d'honneur et spots sous les arbres. Rien là où le parvis n'est pas collé. */
    static List<Spot> parvis(Location o, List<Point> lumieres) {
        List<Spot> l = new ArrayList<>();
        World w = o.getWorld();
        String m = w.getName();
        int ox = o.getBlockX(), oy = o.getBlockY(), oz = o.getBlockZ();
        for (int c : new int[]{-1, 1}) {
            int n = 1;
            for (int x = -86; x <= -38; x += 8) {
                int bx = ox + x, bz = oz + (c < 0 ? 19 : 32);
                Material sol = w.getBlockAt(bx, oy, bz).getType();
                if (!sol.isSolid() || sol == Material.GRASS_BLOCK || !w.getBlockAt(bx, oy + 1, bz).getType().isAir()) continue;
                l.add(spot(o, "balise" + n++, "allee", x + .5, 1, 6.5, c, new double[]{x + .5, 9, 6.5}, "blanc", .6, 0));
                lumieres.add(new Point(m, bx, oy + 1, bz, 9, "allee"));
            }
            n = 1;
            for (int k = 20; k <= 40; k++)
                for (int x = -92; x <= -34; x++) {
                    int bx = ox + x, bz = oz + (c < 0 ? 26 - k : 25 + k);
                    if (w.getBlockAt(bx, oy + 1, bz).getType() != Material.OAK_LOG || w.getBlockAt(bx, oy + 5, bz).getType() != Material.OAK_LOG) continue;
                    // à côté du tronc, là où l'herbe est libre
                    for (int d : new int[]{1, -1}) {
                        if (!w.getBlockAt(bx + d, oy + 1, bz).getType().isAir() || !w.getBlockAt(bx + d, oy, bz).getType().isSolid()) continue;
                        l.add(spot(o, "arbre" + n++, "arbres", x + d + .5, 1, k - .5, c, new double[]{x + .5 + d * .8, 9, k - .5}, "blanc", .8, 3.5));
                        lumieres.add(new Point(m, bx + d, oy + 4, bz, 12, "arbres"));
                        break;
                    }
                }
        }
        return l;
    }

    /** Lanternes et lanternes aquatiques du parvis. */
    static List<Lampe> lampes(Location o) {
        List<Lampe> l = new ArrayList<>();
        World w = o.getWorld();
        for (int x = o.getBlockX() - 92; x <= o.getBlockX() - 34; x++)
            for (int z = o.getBlockZ() - 19; z <= o.getBlockZ() + 70; z++)
                for (int y = o.getBlockY() - 1; y <= o.getBlockY() + 12; y++) {
                    Material t = w.getBlockAt(x, y, z).getType();
                    if (Lampe.SUSPENDUES.contains(t)) l.add(new Lampe("lampadaires", w.getName(), x, y, z));
                    else if (Lampe.PLEINES.contains(t)) l.add(new Lampe("bassins", w.getName(), x, y, z));
                }
        return l;
    }

    /** Éclairage de la façade et de la coupole : des points posés juste devant la pierre, trouvés en lançant des rayons, plus forts en bas. */
    static List<Point> fond(Location o) {
        List<Point> l = new ArrayList<>();
        for (int[] h : new int[][]{{3, 13}, {9, 12}, {15, 12}, {21, 11}, {28, 11}, {34, 10}, {40, 9}})
            for (int i = -6; i <= 6; i++)
                toucher(l, new Location(o.getWorld(), o.getX() - 35.5, o.getY() + h[0] + .5, o.getZ() + 26 + 34 * i / 6.0), new Vector(1, 0, 0), 26, h[1] + 2, "facade");
        for (int i = 0; i < 12; i++) {
            double t = Math.PI * 2 * (i + .5) / 12;
            Vector v = new Vector(Math.cos(t), 0, Math.sin(t));
            for (double h : new double[]{47, 58, 66, 76})
                if (h < 70 || i % 3 == 0)
                    toucher(l, new Location(o.getWorld(), o.getX() + 50 + 22 * v.getX(), o.getY() + h, o.getZ() + 26 + 22 * v.getZ()), v.clone().multiply(-1), 21, 13, "coupole");
        }
        return l;
    }

    private static void toucher(List<Point> l, Location de, Vector v, double loin, int niveau, String groupe) {
        RayTraceResult r = de.getWorld().rayTraceBlocks(de, v, loin, FluidCollisionMode.NEVER, true);
        if (r == null || r.getHitBlock() == null || r.getHitBlockFace() == null) return;
        Block b = r.getHitBlock().getRelative(r.getHitBlockFace());
        if (b.getType().isAir()) l.add(new Point(b.getWorld().getName(), b.getX(), b.getY(), b.getZ(), niveau, groupe));
    }
}
