package fr.wozorfoz.lumieres;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.entity.BlockDisplay;
import org.bukkit.entity.Display;
import org.bukkit.entity.Entity;
import org.bukkit.util.Transformation;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.util.UUID;

/**
 * Une lyre ou un PAR du datapack wz_scene, avec son faisceau.
 *
 * Conventions : le faisceau est un block_display allongé le long de son +z local, orienté par le lacet
 * et le tangage de l'entité (comme le regard d'un joueur). Les mouvements passent par la durée de
 * téléportation des entités d'affichage : c'est le jeu du joueur qui lisse le mouvement, le serveur
 * n'envoie qu'une position cible.
 */
final class Projecteur {

    enum Type { LYRE, PAR }

    final String nom;
    String groupe;
    final Type type;
    final String monde;
    final UUID tete;        // tête de lyre, ou le PAR lui-même
    final UUID socle;       // socle de la lyre (null pour un PAR)
    final float repos;      // inclinaison de repos du modèle, en degrés vers le haut (négatif = vers le bas)
    final float lacetBase;  // lacet du faisceau quand la lyre est au repos

    // état
    UUID faisceau;
    boolean allume;
    Material couleur = Material.WHITE_STAINED_GLASS;
    float pan;              // degrés, positif = vers la droite du projecteur
    float elevation;        // degrés au-dessus de l'horizontale
    boolean visible = true;
    LumieresPlugin plugin;

    // effets
    Balayage balayage;
    int strobe;             // période en ticks (0 = aucun)
    long prochainStrobe;

    static final class Balayage {
        float panA, panB, elevation;
        int demi;
        long prochain;
        boolean versB = true;
    }

    Projecteur(String nom, String groupe, Type type, String monde, UUID tete, UUID socle, float repos, float lacetBase) {
        this.nom = nom;
        this.groupe = groupe;
        this.type = type;
        this.monde = monde;
        this.tete = tete;
        this.socle = socle;
        this.repos = repos;
        this.lacetBase = lacetBase;
        this.elevation = repos;
    }

    Entity entiteTete() {
        return Bukkit.getEntity(tete);
    }

    BlockDisplay entiteFaisceau() {
        if (faisceau == null) return null;
        Entity e = Bukkit.getEntity(faisceau);
        return e instanceof BlockDisplay b && b.isValid() ? b : null;
    }

    float lacetFaisceau() {
        return normaliser(lacetBase + pan);
    }

    float tangageFaisceau() {
        return -elevation;
    }

    /** Point de départ du faisceau : axe de la tête (lyre) ou centre de l'optique (PAR). */
    Location origine() {
        Entity t = entiteTete();
        if (t == null) return null;
        Location l = t.getLocation().clone();
        if (type == Type.PAR) l.add(0, repos > 0 ? -1 / 16.0 : 1 / 16.0, 0);
        return l;
    }

    /**
     * Oriente la lyre (socle, tête et faisceau) en `ticks` ticks (0 = immédiat).
     * Tout passe par la transformation interne des entités d'affichage, interpolée de la même façon
     * chez le joueur pour les trois : ils bougent ensemble. Les entités gardent leur orientation de pose.
     */
    void orienter(float nouveauPan, float nouvelleElevation, int ticks) {
        pan = nouveauPan;
        elevation = Math.max(-90f, Math.min(90f, nouvelleElevation));
        int d = Math.max(0, ticks);
        if (type == Type.LYRE) {
            // socle : seulement le pan ; tête : pan puis bascule (son modèle est déjà incliné de `repos`)
            transformer(Bukkit.getEntity(socle), rotation(pan, 0), new Vector3f(), new Vector3f(1, 1, 1), d);
            transformer(entiteTete(), rotation(pan, elevation - repos), new Vector3f(), new Vector3f(1, 1, 1), d);
        }
        BlockDisplay b = entiteFaisceau();
        if (b != null) appliquerFaisceau(b, d);
    }

    /**
     * Rotation locale (lacet en plus vers la droite, bascule vers le haut) dans le repère de l'entité.
     * Pour la tête retournée par le rendu des objets, « vers le haut » de son optique correspond à +x local,
     * comme pour le faisceau dont l'axe est -z local : les deux utilisent donc la même rotation.
     */
    private static Quaternionf rotation(float panDeg, float basculeDeg) {
        return new Quaternionf().rotateY((float) Math.toRadians(-panDeg)).rotateX((float) Math.toRadians(basculeDeg));
    }

    private void appliquerFaisceau(BlockDisplay b, int ticks) {
        float largeur = plugin.largeur(type);
        float longueur = longueurUtile(plugin.longueur(type));
        // Le faisceau part de l'axe de la tête et s'étend le long de +z local, retourné d'un demi-tour pour
        // suivre l'optique (-z local). Aucun décalage le long du faisceau : pendant un mouvement, le jeu
        // interpole la translation en ligne droite et la rotation en arc ; une translation longue (la
        // longueur du faisceau) ferait décrocher le faisceau de la lyre en cours de mouvement.
        Quaternionf q = rotation(pan, elevation).rotateY((float) Math.PI);
        Vector3f decalage = new Vector3f(-largeur / 2, -largeur / 2, 0);
        transformer(b, q, q.transform(decalage), new Vector3f(largeur, largeur, longueur), ticks);
    }

    /**
     * Longueur jusqu'au premier bloc plein rencontré (sol, mur, décor), au plus `max`.
     * Calculé une fois par mouvement : 4 essais par bloc, sur la position d'arrivée du faisceau.
     * Barrières, vitres, barreaux, tapis et feuillages ne l'arrêtent pas.
     */
    private float longueurUtile(float max) {
        Location o = origine();
        if (o == null) return max;
        double lacet = Math.toRadians(lacetBase + pan), tangage = Math.toRadians(-elevation);
        double dx = -Math.sin(lacet) * Math.cos(tangage), dy = -Math.sin(tangage), dz = Math.cos(lacet) * Math.cos(tangage);
        org.bukkit.World w = o.getWorld();
        for (double t = 0.5; t <= max; t += 0.25) {
            int x = (int) Math.floor(o.getX() + dx * t), y = (int) Math.floor(o.getY() + dy * t), z = (int) Math.floor(o.getZ() + dz * t);
            if (!w.isChunkLoaded(x >> 4, z >> 4)) return (float) t;
            if (w.getBlockAt(x, y, z).getType().isOccluding()) return (float) Math.max(0.5, t);
        }
        return max;
    }

    private static void transformer(Entity e, Quaternionf q, Vector3f translation, Vector3f echelle, int ticks) {
        if (!(e instanceof Display disp) || !e.isValid()) return;
        disp.setInterpolationDelay(0);
        disp.setInterpolationDuration(ticks);
        disp.setTransformation(new Transformation(translation, q, echelle, new Quaternionf()));
    }

    /** Allume (crée le faisceau si besoin). */
    void allumer(LumieresPlugin plugin) {
        this.plugin = plugin;
        allume = true;
        BlockDisplay b = entiteFaisceau();
        if (b == null) {
            Location o = origine();
            Entity t = entiteTete();
            if (o == null || t == null) return;
            // même lacet que l'objet posé, à plat : les rotations se font ensuite dans la transformation
            o.setYaw(t.getLocation().getYaw());
            o.setPitch(0);
            b = o.getWorld().spawn(o, BlockDisplay.class, d -> {
                d.setPersistent(false);
                d.addScoreboardTag("wzl_faisceau");
                d.setBlock(Bukkit.createBlockData(couleur));
                d.setBrightness(new Display.Brightness(15, 15));
                d.setViewRange(plugin.porteeAffichage());
                d.setShadowRadius(0);
            });
            faisceau = b.getUniqueId();
        }
        visible = true;
        b.setBlock(Bukkit.createBlockData(couleur));
        appliquerFaisceau(b, 0);
    }

    void eteindre() {
        allume = false;
        BlockDisplay b = entiteFaisceau();
        if (b != null) b.remove();
        faisceau = null;
        balayage = null;
        strobe = 0;
    }

    void changerCouleur(Material m) {
        couleur = m;
        BlockDisplay b = entiteFaisceau();
        if (b != null && visible) b.setBlock(Bukkit.createBlockData(m));
    }

    /**
     * Strobe : on change seulement le bloc affiché (verre ou rien), sans toucher à la transformation,
     * pour ne pas interrompre un mouvement en cours.
     */
    void appliquerVisibilite(LumieresPlugin plugin) {
        this.plugin = plugin;
        BlockDisplay b = entiteFaisceau();
        if (b != null) b.setBlock(Bukkit.createBlockData(visible ? couleur : Material.AIR));
    }

    static float normaliser(float a) {
        a %= 360f;
        if (a >= 180f) a -= 360f;
        if (a < -180f) a += 360f;
        return a;
    }

    /** Équivalent de `cible` le plus proche de `actuel` (évite un tour complet en passant par ±180°). */
    static float lacetProche(float actuel, float cible) {
        float d = normaliser(cible - actuel);
        return actuel + d;
    }
}
