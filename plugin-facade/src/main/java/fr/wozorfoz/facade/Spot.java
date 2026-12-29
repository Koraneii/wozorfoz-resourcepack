package fr.wozorfoz.facade;

import org.bukkit.Bukkit;
import org.bukkit.FluidCollisionMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.data.BlockData;
import org.bukkit.entity.BlockDisplay;
import org.bukkit.entity.Display;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.util.RayTraceResult;
import org.bukkit.util.Transformation;
import org.bukkit.util.Vector;
import org.joml.Quaternionf;
import org.joml.Vector3f;

/**
 * Une lyre posée au sol, qui va et vient entre deux points. Ses entités ne sont pas enregistrées dans le monde :
 * enlever le plugin enlève tout.
 */
final class Spot {
    static final String MARQUE = "wzf_spot";
    private static final float REPOS = 22.5f;       // la tête du modèle est déjà levée de 22,5°

    String nom, groupe = "", monde;
    int x, y, z;                                    // bloc où la lyre est posée
    Vector a, b;                                    // points visés, aux deux bouts du balayage
    String couleur = "blanc";
    double periode = 16;                            // secondes pour un aller-retour, 0 = fixe sur le point a
    double decalage;                                // part de la période, de 0 à 1

    private ItemDisplay socle, tete;
    private BlockDisplay faisceau;
    /** Bloc d'air juste devant l'endroit touché, ou null. */
    Block touche;

    World monde() {
        return Bukkit.getWorld(monde);
    }

    private double hauteurAxe(double taille) {
        return .5 * taille + .125 * taille;
    }

    Location pivot(double taille) {
        return new Location(monde(), x + .5, y + hauteurAxe(taille), z + .5, 0, 0);
    }

    private static ItemStack objet(String modele) {
        ItemStack it = new ItemStack(Material.PAPER);
        ItemMeta m = it.getItemMeta();
        m.setItemModel(new NamespacedKey("wozorfoz", modele));
        it.setItemMeta(m);
        return it;
    }

    private ItemDisplay piece(World w, double h, String modele, float taille) {
        return w.spawn(new Location(w, x + .5, y + h, z + .5, 0, 0), ItemDisplay.class, d -> {
            d.setPersistent(false);
            d.addScoreboardTag(MARQUE);
            d.setItemStack(objet(modele));
            d.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.FIXED);
            d.setViewRange(2f);
            d.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(taille, taille, taille), new Quaternionf()));
        });
    }

    boolean charge() {
        World w = monde();
        return w != null && w.isChunkLoaded(x >> 4, z >> 4);
    }

    /** Pose la lyre si besoin. */
    private void poser(FacadePlugin p) {
        World w = monde();
        float t = p.taille();
        if (socle == null || !socle.isValid()) socle = piece(w, .5 * t, "lyre_socle", t);
        if (tete == null || !tete.isValid()) tete = piece(w, hauteurAxe(t), "lyre_tete", t);
        if (faisceau == null || !faisceau.isValid()) {
            faisceau = w.spawn(pivot(t), BlockDisplay.class, d -> {
                d.setPersistent(false);
                d.addScoreboardTag(MARQUE);
                d.setBrightness(new Display.Brightness(15, 15));
                d.setViewRange(3f);
                d.setBlock(Material.AIR.createBlockData());
            });
        }
    }

    void retirer() {
        for (Display d : new Display[]{socle, tete, faisceau}) if (d != null) d.remove();
        socle = tete = null;
        faisceau = null;
        touche = null;
    }

    Vector but(double secondes) {
        if (periode <= 0) return a.clone();
        double k = .5 - .5 * Math.cos(2 * Math.PI * (secondes / periode + decalage));
        return a.clone().multiply(1 - k).add(b.clone().multiply(k));
    }

    /** Oriente la lyre vers le point qu'elle doit viser dans `pas` ticks ; le jeu lisse entre les deux. */
    void avancer(FacadePlugin p, boolean allume, double secondes, int pas) {
        if (!charge()) {
            touche = null;
            return;
        }
        poser(p);
        BlockData cone = allume ? p.cone(couleur) : Material.AIR.createBlockData();
        if (!faisceau.getBlock().equals(cone)) faisceau.setBlock(cone);
        if (!allume) {
            touche = null;
            return;
        }
        Location o = pivot(p.taille());
        Vector v = but(secondes).subtract(o.toVector());
        double plat = Math.hypot(v.getX(), v.getZ());
        // à lacet 0, l'avant du modèle regarde le nord (lacet 180)
        float pan = (float) (Math.toDegrees(Math.atan2(-v.getX(), v.getZ())) - 180);
        float el = (float) Math.toDegrees(Math.atan2(v.getY(), plat));
        v.normalize();
        RayTraceResult r = o.getWorld().rayTraceBlocks(o.clone().add(v.clone().multiply(1.2)), v, 110, FluidCollisionMode.NEVER, true);
        double loin = r == null ? 90 : r.getHitPosition().distance(o.toVector());
        Block c = r == null || r.getHitBlock() == null || r.getHitBlockFace() == null ? null : r.getHitBlock().getRelative(r.getHitBlockFace());
        // la lumière avance par petits bonds : chaque déplacement fait redessiner les alentours chez le joueur
        double saut = p.saut();
        if (c == null) touche = null;
        else if (c.getType().isAir() && (touche == null || !touche.getType().isAir()
                || touche.getLocation().distanceSquared(c.getLocation()) >= saut * saut)) touche = c;
        float t = p.taille();
        Quaternionf tour = new Quaternionf().rotateY((float) Math.toRadians(-pan));
        bouger(socle, new Quaternionf(tour), new Vector3f(t, t, t), pas);
        bouger(tete, new Quaternionf(tour).rotateX((float) Math.toRadians(el - REPOS)), new Vector3f(t, t, t), pas);
        // largeur proportionnelle à la longueur : l'ouverture du cône reste la même quand il passe d'une colonne au mur
        float l = (float) Math.min(9, loin * p.ouverture());
        bouger(faisceau, new Quaternionf(tour).rotateX((float) Math.toRadians(el)).rotateY((float) Math.PI), new Vector3f(l, l, (float) loin / 2f), pas);
    }

    private static void bouger(Display d, Quaternionf q, Vector3f echelle, int pas) {
        d.setInterpolationDelay(0);
        d.setInterpolationDuration(pas + 1);
        d.setTransformation(new Transformation(new Vector3f(), q, echelle, new Quaternionf()));
    }
}
