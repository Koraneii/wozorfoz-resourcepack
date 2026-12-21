package fr.wozorfoz.eclairage;

import org.bukkit.Location;
import org.bukkit.block.BlockFace;

/**
 * Déplacement d'une scène, transmis par WzScene : rotation par quarts de tour autour de l'ancre,
 * puis translation. Arguments : monde ox oy oz dx dy dz quarts x1 y1 z1 x2 y2 z2
 * (ancre = centre du bloc d'ancre, région source en coordonnées de blocs, bornes incluses).
 */
final class Transfo {
    final String monde;
    final double ox, oy, oz;
    final int dx, dy, dz, quarts;
    final int x1, y1, z1, x2, y2, z2;

    private Transfo(String monde, double ox, double oy, double oz, int dx, int dy, int dz, int quarts,
                    int x1, int y1, int z1, int x2, int y2, int z2) {
        this.monde = monde;
        this.ox = ox; this.oy = oy; this.oz = oz;
        this.dx = dx; this.dy = dy; this.dz = dz;
        this.quarts = Math.floorMod(quarts, 4);
        this.x1 = Math.min(x1, x2); this.y1 = Math.min(y1, y2); this.z1 = Math.min(z1, z2);
        this.x2 = Math.max(x1, x2); this.y2 = Math.max(y1, y2); this.z2 = Math.max(z1, z2);
    }

    /** Lit les 14 arguments à partir de a[i] ; null si incomplets ou invalides. */
    static Transfo lire(String[] a, int i) {
        if (a.length < i + 14) return null;
        try {
            return new Transfo(a[i], Double.parseDouble(a[i + 1]), Double.parseDouble(a[i + 2]), Double.parseDouble(a[i + 3]),
                    Integer.parseInt(a[i + 4]), Integer.parseInt(a[i + 5]), Integer.parseInt(a[i + 6]), Integer.parseInt(a[i + 7]),
                    Integer.parseInt(a[i + 8]), Integer.parseInt(a[i + 9]), Integer.parseInt(a[i + 10]),
                    Integer.parseInt(a[i + 11]), Integer.parseInt(a[i + 12]), Integer.parseInt(a[i + 13]));
        } catch (NumberFormatException e) {
            return null;
        }
    }

    /** Le point est-il dans la région source ? */
    boolean dans(String w, double x, double y, double z) {
        return monde.equals(w) && x >= x1 && x < x2 + 1 && y >= y1 && y < y2 + 1 && z >= z1 && z < z2 + 1;
    }

    boolean dansBloc(String w, int x, int y, int z) {
        return dans(w, x + 0.5, y + 0.5, z + 0.5);
    }

    boolean dans(Location l) {
        return l != null && l.getWorld() != null && dans(l.getWorld().getName(), l.getX(), l.getY(), l.getZ());
    }

    /** Nouvelle position d'un point. Un quart de tour = +90° de lacet : (x, z) devient (-z, x) autour de l'ancre. */
    double[] point(double x, double y, double z) {
        double rx = x - ox, rz = z - oz;
        for (int k = 0; k < quarts; k++) {
            double t = rx;
            rx = -rz;
            rz = t;
        }
        return new double[]{ox + rx + dx, y + dy, oz + rz + dz};
    }

    int[] bloc(int x, int y, int z) {
        double[] p = point(x + 0.5, y + 0.5, z + 0.5);
        return new int[]{(int) Math.floor(p[0]), (int) Math.floor(p[1]), (int) Math.floor(p[2])};
    }

    float lacet(float yaw) {
        float r = yaw + 90f * quarts;
        while (r > 180f) r -= 360f;
        while (r <= -180f) r += 360f;
        return r;
    }

    Location location(Location l) {
        double[] p = point(l.getX(), l.getY(), l.getZ());
        return new Location(l.getWorld(), p[0], p[1], p[2], lacet(l.getYaw()), l.getPitch());
    }

    BlockFace face(BlockFace f) {
        BlockFace r = f;
        for (int k = 0; k < quarts; k++) {
            r = switch (r) {
                case NORTH -> BlockFace.EAST;
                case EAST -> BlockFace.SOUTH;
                case SOUTH -> BlockFace.WEST;
                case WEST -> BlockFace.NORTH;
                default -> r;
            };
        }
        return r;
    }
}
