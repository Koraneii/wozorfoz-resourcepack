package fr.wozorfoz.facade;

import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.datacomponent.item.DyedItemColor;
import org.bukkit.Bukkit;
import org.bukkit.Color;
import org.bukkit.FluidCollisionMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.World;
import org.bukkit.block.Block;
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
 * Un spot encastré dans le sol : platine, lentille et court départ de faisceau. Ses entités ne sont pas enregistrées dans
 * le monde : enlever le plugin enlève tout.
 */
final class Spot {
    static final String MARQUE = "wzf_spot";

    String nom, groupe = "", monde;
    double x, y, z;                                 // centre du spot, au niveau du sol
    Vector but;                                     // point visé
    String couleur = "blanc";
    float taille = 1;                               // 1 = platine de 14 pixels
    double longueur = 7;                            // départ de faisceau en blocs, 0 = aucun
    int touche;                                     // lumière posée au point visé, 0 = aucune

    private ItemDisplay platine, lentille;
    private BlockDisplay faisceau;
    private String etat = "";                       // dernier réglage envoyé au faisceau
    private int lueur = -1;
    private String teinte = "";
    /** Bloc d'air devant l'endroit visé, ou null. */
    Block impact;

    World monde() {
        return Bukkit.getWorld(monde);
    }

    boolean charge() {
        World w = monde();
        return w != null && w.isChunkLoaded((int) Math.floor(x) >> 4, (int) Math.floor(z) >> 4);
    }

    private static ItemStack objet(String modele) {
        ItemStack it = new ItemStack(Material.PAPER);
        ItemMeta m = it.getItemMeta();
        m.setItemModel(new NamespacedKey("wozorfoz", modele));
        it.setItemMeta(m);
        return it;
    }

    private ItemDisplay piece(World w, String modele) {
        return w.spawn(new Location(w, x, y + .5 * taille, z, 0, 0), ItemDisplay.class, d -> {
            d.setPersistent(false);
            d.addScoreboardTag(MARQUE);
            d.setItemStack(objet(modele));
            d.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.FIXED);
            d.setViewRange(1.5f);
            d.setTransformation(new Transformation(new Vector3f(), new Quaternionf(), new Vector3f(taille, taille, taille), new Quaternionf()));
        });
    }

    void retirer() {
        for (Display d : new Display[]{platine, lentille, faisceau}) if (d != null) d.remove();
        platine = lentille = null;
        faisceau = null;
        impact = null;
        etat = "";
    }

    private Location optique() {
        return new Location(monde(), x, y + .07 * taille, z, 0, 0);
    }

    /** Pose le spot si besoin et suit l'état de son groupe. */
    void appliquer(FacadePlugin p, Groupe g) {
        if (!charge()) return;
        World w = monde();
        if (platine == null || !platine.isValid()) platine = piece(w, "spot_sol");
        if (lentille == null || !lentille.isValid()) {
            lentille = piece(w, "spot_sol_lentille");
            lueur = -1;
            teinte = "";
        }
        if (!teinte.equals(couleur)) {
            teinte = couleur;
            ItemStack it = objet("spot_sol_lentille");
            it.setData(DataComponentTypes.DYED_COLOR, DyedItemColor.dyedItemColor(Color.fromRGB(FacadePlugin.rvb(couleur))));
            lentille.setItemStack(it);
        }
        int n = g.lumiere(15);
        if (n != lueur) {
            lueur = n;
            // la part de ciel suit l'heure du jeu : éteinte, la lentille redevient une vitre ordinaire
            lentille.setBrightness(new Display.Brightness(n, n > 0 ? 15 : 8));
        }
        if (touche > 0 && impact == null) impact = chercherImpact();
        if (longueur > 0) rayonner(p, g);
    }

    private Block chercherImpact() {
        Location o = optique();
        Vector v = but.clone().subtract(o.toVector()).normalize();
        RayTraceResult r = o.getWorld().rayTraceBlocks(o.clone().add(v.clone().multiply(.3)), v, 110, FluidCollisionMode.NEVER, true);
        if (r == null || r.getHitBlock() == null || r.getHitBlockFace() == null) return null;
        Block c = r.getHitBlock().getRelative(r.getHitBlockFace());
        return c.getType().isAir() ? c : null;
    }

    private void rayonner(FacadePlugin p, Groupe g) {
        boolean neuf = faisceau == null || !faisceau.isValid();
        if (neuf) {
            faisceau = monde().spawn(optique(), BlockDisplay.class, d -> {
                d.setPersistent(false);
                d.addScoreboardTag(MARQUE);
                d.setBrightness(new Display.Brightness(15, 15));
                d.setViewRange(3f);
                d.setBlock(Material.AIR.createBlockData());
                d.setTransformation(forme(0));
            });
            etat = "";
        }
        boolean on = g.veut && g.niveau > 0;
        if (!on && g.prog <= 0) {
            // fondu terminé : plus rien à dessiner
            if (!etat.isEmpty()) faisceau.setBlock(Material.AIR.createBlockData());
            etat = "";
            return;
        }
        String e = on + " " + g.niveau + " " + couleur + " " + longueur;
        if (e.equals(etat)) return;
        etat = e;
        // le faisceau pousse ou se rétracte : une seule consigne, et c'est le jeu du joueur qui lisse
        double reste = on ? 1 - g.prog : g.prog;
        int ticks = neuf && g.prog >= 1 ? 0 : (int) Math.max(6, Math.round(reste * g.duree * 20));
        if (on) faisceau.setBlock(p.cone(couleur));
        faisceau.setInterpolationDelay(0);
        faisceau.setInterpolationDuration(ticks);
        faisceau.setTransformation(forme(on ? longueur * (.4 + .6 * g.niveau / 15) : 0));
    }

    private Transformation forme(double l) {
        Vector v = but.clone().subtract(optique().toVector());
        float pan = (float) (Math.toDegrees(Math.atan2(-v.getX(), v.getZ())) - 180);
        float el = (float) Math.toDegrees(Math.atan2(v.getY(), Math.hypot(v.getX(), v.getZ())));
        Quaternionf q = new Quaternionf().rotateY((float) Math.toRadians(-pan)).rotateX((float) Math.toRadians(el)).rotateY((float) Math.PI);
        float k = (float) Math.max(.01, l);
        return new Transformation(new Vector3f(), q, new Vector3f(k * .36f, k * .36f, k / 2), new Quaternionf());
    }
}
