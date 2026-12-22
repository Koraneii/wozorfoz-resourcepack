package fr.wozorfoz.lasers;

import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.datacomponent.item.DyedItemColor;
import net.kyori.adventure.key.Key;
import org.bukkit.Bukkit;
import org.bukkit.Color;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.entity.Display;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.inventory.ItemStack;
import org.bukkit.util.Transformation;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.util.UUID;

/** Un laser : une source et plusieurs rayons fins, disposés en figure (éventail, vague, tunnel, ciseaux). */
final class Laser {
    static final Key MODELE = Key.key("wozorfoz", "faisceau_laser");

    final String nom;
    String groupe;
    String monde;
    double x, y, z;       // sortie des rayons
    float lacet;          // direction de l'avant
    boolean suspendu;

    boolean allume;
    int rvb = 0x40FF40;
    long allumeLe = -1;
    UUID[] rayons;
    boolean[] visibles;

    // figure en cours
    String figure = "eventail";
    double ouverture = 60, amplitude, periode = 40, inclinaison;
    long debut;
    boolean anime;
    // effets d'allumage
    double chenillard;    // ticks par pas (0 = aucun)
    int largeur = 2;
    double strobe;
    long effetDebut;

    Laser(String nom, boolean suspendu) {
        this.nom = nom;
        this.suspendu = suspendu;
        this.inclinaison = suspendu ? -15 : 25;
    }

    private ItemDisplay entite(int i) {
        return rayons != null && rayons[i] != null && Bukkit.getEntity(rayons[i]) instanceof ItemDisplay d && d.isValid() ? d : null;
    }

    /** Crée les rayons manquants (éteints). Faux si la zone n'est pas chargée. */
    boolean creer(LasersPlugin p) {
        int n = p.rayons();
        if (rayons == null || rayons.length != n) {
            supprimer();
            rayons = new UUID[n];
            visibles = new boolean[n];
        }
        World w = Bukkit.getWorld(monde);
        if (w == null || !w.isChunkLoaded((int) Math.floor(x) >> 4, (int) Math.floor(z) >> 4)) return false;
        for (int i = 0; i < n; i++) {
            if (entite(i) != null) continue;
            // comme les objets de scène : l'avant du modèle est à lacet + 180
            Location l = new Location(w, x, y, z, lacet + 180, 0);
            rayons[i] = w.spawn(l, ItemDisplay.class, d -> {
                d.setPersistent(false);
                d.addScoreboardTag("wzla_rayon");
                d.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.FIXED);
                d.setBrightness(new Display.Brightness(15, 15));
                d.setViewRange(p.portee());
            }).getUniqueId();
            visibles[i] = false;
        }
        return true;
    }

    void supprimer() {
        if (rayons == null) return;
        for (int i = 0; i < rayons.length; i++) {
            ItemDisplay d = entite(i);
            if (d != null) d.remove();
            rayons[i] = null;
        }
    }

    /** Pan et inclinaison du rayon i (degrés) à l'instant t (ticks depuis le début de la figure). */
    private double[] angle(int i, int n, double t) {
        double u = n == 1 ? 0 : 2.0 * i / (n - 1) - 1;                 // -1 à 1
        double tour = 2 * Math.PI * t / Math.max(2, periode);
        return switch (figure) {
            case "vague" -> new double[]{u * ouverture / 2, inclinaison + amplitude * Math.sin(tour + u * Math.PI)};
            case "ciseaux" -> new double[]{u * ouverture / 2 * (0.5 + 0.5 * Math.cos(tour)), inclinaison};
            case "balayage" -> new double[]{u * ouverture / 2 + amplitude * Math.sin(tour), inclinaison};
            case "tunnel" -> {
                double a = tour + 2 * Math.PI * i / n;
                yield new double[]{ouverture / 2 * Math.cos(a), inclinaison + ouverture / 2 * Math.sin(a)};
            }
            default -> new double[]{u * ouverture / 2, inclinaison};
        };
    }

    void orienter(LasersPlugin p, double t, int ticks) {
        if (!creer(p)) return;
        float la = p.largeur(), lo = p.longueur();
        for (int i = 0; i < rayons.length; i++) {
            ItemDisplay d = entite(i);
            if (d == null) continue;
            double[] a = angle(i, rayons.length, t);
            Quaternionf q = new Quaternionf().rotateY((float) Math.toRadians(-a[0])).rotateX((float) Math.toRadians(a[1]));
            d.setInterpolationDelay(0);
            d.setInterpolationDuration(ticks);
            d.setTransformation(new Transformation(new Vector3f(), q, new Vector3f(la, la, lo / 1.5f), new Quaternionf()));
        }
    }

    /** Affiche ou cache chaque rayon selon les effets ; n'envoie que ce qui change. */
    void afficher(long tick, boolean forcer) {
        if (rayons == null) return;
        long e = tick - effetDebut;
        boolean noir = strobe > 0 && ((long) (2 * e / strobe)) % 2 == 1;
        int n = rayons.length;
        for (int i = 0; i < n; i++) {
            boolean v = allume && !noir;
            if (v && chenillard > 0) v = Math.floorMod(i - (long) (e / chenillard), (long) n) < largeur;
            if (v == visibles[i] && !forcer) continue;
            ItemDisplay d = entite(i);
            if (d == null) continue;
            visibles[i] = v;
            if (!v) {
                d.setItemStack(null);
                continue;
            }
            ItemStack it = new ItemStack(Material.PAPER);
            it.setData(DataComponentTypes.ITEM_MODEL, MODELE);
            it.setData(DataComponentTypes.DYED_COLOR, DyedItemColor.dyedItemColor(Color.fromRGB(rvb)));
            d.setItemStack(it);
        }
    }
}
