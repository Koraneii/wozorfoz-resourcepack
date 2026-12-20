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

    /** Oriente la lyre (socle, tête et faisceau) en `ticks` ticks (0 = immédiat, 59 au plus). */
    void orienter(float nouveauPan, float nouvelleElevation, int ticks) {
        pan = nouveauPan;
        elevation = Math.max(-90f, Math.min(90f, nouvelleElevation));
        int d = Math.max(0, Math.min(59, ticks));
        float lacet = lacetFaisceau();
        float tangage = tangageFaisceau();
        if (type == Type.LYRE) {
            tourner(Bukkit.getEntity(socle), normaliser(lacet + 180), 0, d);
            // la tête est retournée par le rendu des objets : lacet + 180, et son modèle est déjà incliné de `repos`
            tourner(entiteTete(), normaliser(lacet + 180), elevation - repos, d);
        }
        tourner(entiteFaisceau(), lacet, tangage, d);
    }

    private static void tourner(Entity e, float lacet, float tangage, int ticks) {
        if (!(e instanceof Display disp) || !e.isValid()) return;
        Runnable bouger = () -> {
            if (!e.isValid()) return;
            Location l = e.getLocation();
            l.setYaw(lacetProche(l.getYaw(), lacet));
            l.setPitch(tangage);
            e.teleport(l);
        };
        if (disp.getTeleportDuration() == ticks) {
            bouger.run();
        } else {
            // la nouvelle durée doit arriver chez le joueur avant le déplacement : on bouge au tick suivant
            disp.setTeleportDuration(ticks);
            Bukkit.getScheduler().runTask(org.bukkit.plugin.java.JavaPlugin.getPlugin(LumieresPlugin.class), bouger);
        }
    }

    /** Allume (crée le faisceau si besoin). */
    void allumer(LumieresPlugin plugin) {
        allume = true;
        BlockDisplay b = entiteFaisceau();
        if (b == null) {
            Location o = origine();
            if (o == null) return;
            o.setYaw(lacetFaisceau());
            o.setPitch(tangageFaisceau());
            float largeur = plugin.largeur(type), longueur = plugin.longueur(type);
            b = o.getWorld().spawn(o, BlockDisplay.class, d -> {
                d.setPersistent(false);
                d.addScoreboardTag("wzl_faisceau");
                d.setBlock(Bukkit.createBlockData(couleur));
                d.setBrightness(new Display.Brightness(15, 15));
                d.setViewRange(plugin.porteeAffichage());
                d.setShadowRadius(0);
                d.setTransformation(forme(largeur, longueur, true));
            });
            faisceau = b.getUniqueId();
        } else {
            b.setBlock(Bukkit.createBlockData(couleur));
        }
        visible = true;
        appliquerVisibilite(plugin);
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
        if (b != null) b.setBlock(Bukkit.createBlockData(m));
    }

    void appliquerVisibilite(LumieresPlugin plugin) {
        BlockDisplay b = entiteFaisceau();
        if (b == null) return;
        b.setInterpolationDelay(0);
        b.setInterpolationDuration(0);
        b.setTransformation(forme(plugin.largeur(type), plugin.longueur(type), visible));
    }

    /** Barre de largeur x largeur x longueur, qui part juste devant l'optique. */
    private static Transformation forme(float largeur, float longueur, boolean visible) {
        float k = visible ? 1f : 0f;
        return new Transformation(
                new Vector3f(-largeur / 2 * k, -largeur / 2 * k, 0.3f),
                new Quaternionf(),
                new Vector3f(largeur * k, largeur * k, longueur * k),
                new Quaternionf());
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
