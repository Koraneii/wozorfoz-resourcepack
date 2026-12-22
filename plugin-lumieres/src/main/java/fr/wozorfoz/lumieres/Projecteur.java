package fr.wozorfoz.lumieres;

import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.datacomponent.item.DyedItemColor;
import org.bukkit.Bukkit;
import org.bukkit.Color;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.inventory.ItemStack;
import java.util.Map;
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

    enum Type { LYRE, PAR, LED, NEON }

    final String nom;
    String groupe;
    final Type type;
    final String monde;
    final UUID tete;        // tête de lyre, ou le PAR lui-même
    final UUID socle;       // socle de la lyre (null pour un PAR)
    final float repos;      // inclinaison de repos du modèle, en degrés vers le haut (négatif = vers le bas)
    float lacetBase;        // lacet du faisceau quand la lyre est au repos (change si la scène tourne)

    // état
    UUID faisceau;
    boolean allume;
    Material couleur = Material.WHITE_STAINED_GLASS;
    float pan;              // degrés, positif = vers la droite du projecteur
    float elevation;        // degrés au-dessus de l'horizontale
    boolean visible = true;
    long allumeLe = -1;     // tick du dernier allumage depuis le noir
    boolean placee;         // un mouvement a été donné dans le noir : la lyre est déjà en place
    LumieresPlugin plugin;
    float longueur;         // longueur propre du faisceau en blocs (0 = valeur de config.yml)

    // effets
    Balayage balayage;
    int strobe;             // période en ticks (0 = aucun)
    long finFlash;          // tick de fin du flash en cours (0 = aucun)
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

    /** Couleur des néons pour chaque teinte (les néons sont teintés par la couleur de teinture de l'objet). */
    static final Map<Material, Integer> RVB = Map.ofEntries(
            Map.entry(Material.WHITE_STAINED_GLASS, 0xFFFFFF), Map.entry(Material.RED_STAINED_GLASS, 0xFF2020),
            Map.entry(Material.ORANGE_STAINED_GLASS, 0xFF8010), Map.entry(Material.YELLOW_STAINED_GLASS, 0xFFE020),
            Map.entry(Material.LIME_STAINED_GLASS, 0x40FF40), Map.entry(Material.GREEN_STAINED_GLASS, 0x10A020),
            Map.entry(Material.CYAN_STAINED_GLASS, 0x20E8FF), Map.entry(Material.LIGHT_BLUE_STAINED_GLASS, 0x60B0FF),
            Map.entry(Material.BLUE_STAINED_GLASS, 0x2848FF), Map.entry(Material.PURPLE_STAINED_GLASS, 0x9a30FF),
            Map.entry(Material.MAGENTA_STAINED_GLASS, 0xFF30E0), Map.entry(Material.PINK_STAINED_GLASS, 0xFF80C0));
    static final int NEON_ETEINT = 0x3A3A40;

    /** Néon : teinte du tube et lueur (allumé) ou tube éteint. */
    void neon(Material m) {
        if (!(entiteTete() instanceof ItemDisplay d)) return;
        ItemStack it = d.getItemStack();
        int rvb = m == null ? NEON_ETEINT : RVB.getOrDefault(m, 0xFFFFFF);
        it.setData(DataComponentTypes.DYED_COLOR, DyedItemColor.dyedItemColor(Color.fromRGB(rvb)));
        d.setItemStack(it);
        d.setBrightness(m == null ? null : new Display.Brightness(15, 15));
    }

    Entity entiteTete() {
        return Bukkit.getEntity(tete);
    }

    /** Bloc affiché pour une couleur : verre teinté pour les faisceaux, béton (plein, lumineux) pour les LED. */
    org.bukkit.block.data.BlockData donnees(Material m) {
        if (type == Type.LED && m.name().endsWith("_STAINED_GLASS")) {
            Material beton = Material.matchMaterial(m.name().replace("_STAINED_GLASS", "_CONCRETE"));
            if (beton != null) m = beton;
        }
        return Bukkit.createBlockData(m);
    }

    /** Couleur affichée un instant (flash) sans changer la couleur choisie. */
    void afficherTemporaire(Material m) {
        if (type == Type.NEON) {
            neon(m);
            return;
        }
        Display b = entiteFaisceau();
        if (b != null && allume) montrer(b, m);
    }

    Display entiteFaisceau() {
        if (faisceau == null) return null;
        Entity e = Bukkit.getEntity(faisceau);
        return e instanceof Display b && b.isValid() ? b : null;
    }

    /** Faisceau du resource pack (cône fondu), ou verre étiré si le réglage « faisceaux » le demande. */
    private boolean fondu() {
        return type != Type.LED && plugin.faisceauxFondus();
    }

    /** Affiche le faisceau dans cette couleur, ou le cache (null). */
    private void montrer(Display d, Material m) {
        if (d instanceof BlockDisplay b) {
            b.setBlock(m == null ? Bukkit.createBlockData(Material.AIR) : donnees(m));
        } else if (d instanceof ItemDisplay i) {
            if (m == null) {
                i.setItemStack(null);
                return;
            }
            ItemStack it = new ItemStack(Material.PAPER);
            it.setData(DataComponentTypes.ITEM_MODEL, MODELE);
            it.setData(DataComponentTypes.DYED_COLOR, DyedItemColor.dyedItemColor(Color.fromRGB(RVB.getOrDefault(m, 0xFFFFFF))));
            i.setItemStack(it);
        }
    }

    private static final net.kyori.adventure.key.Key MODELE = net.kyori.adventure.key.Key.key("wozorfoz", "faisceau");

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
        elevation = borne(nouvelleElevation);
        // le faisceau d'une lyre existe toujours, même éteint : il suit la tête dans le noir
        if (type == Type.LYRE && plugin != null && entiteFaisceau() == null) creerFaisceau(allume && visible);
        int d = Math.max(0, ticks);
        if (type == Type.LYRE) {
            // socle : seulement le pan ; tête : pan puis bascule (son modèle est déjà incliné de `repos`)
            transformer(Bukkit.getEntity(socle), rotation(pan, 0), new Vector3f(), new Vector3f(1, 1, 1), d);
            transformer(entiteTete(), rotation(pan, elevation - repos), new Vector3f(), new Vector3f(1, 1, 1), d);
        } else if (type == Type.PAR) {
            // PAR : réglé une fois (pas de mouvement en spectacle), le modèle tourne sur lui-même
            transformer(entiteTete(), rotation(pan, elevation - repos), new Vector3f(), new Vector3f(1, 1, 1), d);
        }
        BlockDisplay b = entiteFaisceau();
        if (b != null) appliquerFaisceau(b, d);
    }

    /**
     * Débattement réaliste d'une lyre : suspendue, elle va de la verticale vers le bas jusqu'à 20° au-dessus de
     * l'horizontale (au-delà, la poutre et la lyre elle-même cachent le faisceau) ; posée, c'est l'inverse.
     */
    float borne(float e) {
        if (type != Type.LYRE) return Math.max(-90f, Math.min(90f, e));
        return repos < 0 ? Math.max(-90f, Math.min(20f, e)) : Math.max(-20f, Math.min(90f, e));
    }

    /**
     * Rotation locale (lacet en plus vers la droite, bascule vers le haut) dans le repère de l'entité.
     * Pour la tête retournée par le rendu des objets, « vers le haut » de son optique correspond à +x local,
     * comme pour le faisceau dont l'axe est -z local : les deux utilisent donc la même rotation.
     */
    private static Quaternionf rotation(float panDeg, float basculeDeg) {
        return new Quaternionf().rotateY((float) Math.toRadians(-panDeg)).rotateX((float) Math.toRadians(basculeDeg));
    }

    private void appliquerFaisceau(Display b, int ticks) {
        if (type == Type.LED) {
            // plaque lumineuse sur la face avant de la barre (cellules entre 1 et 3,5 px du bas du bloc)
            transformer(b, new Quaternionf(), new Vector3f(-0.5f, -7f / 16, -0.105f),
                    new Vector3f(1f, 2.5f / 16, 0.02f), 0);
            return;
        }
        float largeur = plugin.largeur(type);
        float longueur = this.longueur > 0 ? this.longueur : plugin.longueur(type);
        if (b instanceof ItemDisplay) {
            // modèle centré, long de 1,5 bloc et large d'un bloc au bout ; le rendu des objets le retourne déjà
            // vers -z local. Au bout, le halo fait deux fois et demie la largeur réglée.
            transformer(b, rotation(pan, elevation), new Vector3f(),
                    new Vector3f(largeur * 2.5f, largeur * 2.5f, longueur / 1.5f), ticks);
            return;
        }
        // Le faisceau part de l'axe de la tête et s'étend le long de +z local, retourné d'un demi-tour pour
        // suivre l'optique (-z local). Aucun décalage le long du faisceau : pendant un mouvement, le jeu
        // interpole la translation en ligne droite et la rotation en arc ; une translation longue (la
        // longueur du faisceau) ferait décrocher le faisceau de la lyre en cours de mouvement.
        Quaternionf q = rotation(pan, elevation).rotateY((float) Math.PI);
        Vector3f decalage = new Vector3f(-largeur / 2, -largeur / 2, 0);
        transformer(b, q, q.transform(decalage), new Vector3f(largeur, largeur, longueur), ticks);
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
        boolean deja = allume;
        allume = true;
        if (type == Type.NEON) {
            visible = true;
            neon(couleur);
            return;
        }
        Display b = entiteFaisceau();
        if (b != null && (deja || type == Type.LYRE)) {
            // déjà orienté : on change seulement la couleur, sans interrompre un mouvement en cours
            visible = true;
            montrer(b, couleur);
            return;
        }
        if (b == null) b = creerFaisceau(true);
        if (b == null) return;
        visible = true;
        montrer(b, couleur);
        appliquerFaisceau(b, 0);
    }

    private Display creerFaisceau(boolean montrer) {
            Location o = origine();
            Entity t = entiteTete();
            if (o == null || t == null) return null;
            // même lacet que l'objet posé, à plat : les rotations se font ensuite dans la transformation
            o.setYaw(t.getLocation().getYaw());
            o.setPitch(0);
            Class<? extends Display> genre = fondu() ? ItemDisplay.class : BlockDisplay.class;
            Display b = o.getWorld().spawn(o, genre, d -> {
                d.setPersistent(false);
                d.addScoreboardTag("wzl_faisceau");
                montrer(d, montrer ? couleur : null);
                if (d instanceof ItemDisplay x) x.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.FIXED);
                d.setBrightness(new Display.Brightness(15, 15));
                d.setViewRange(plugin.porteeAffichage());
                d.setShadowRadius(0);
            });
            faisceau = b.getUniqueId();
            appliquerFaisceau(b, 0);
            return b;
    }

    void eteindre() {
        allume = false;
        if (type == Type.NEON) neon(null);
        balayage = null;
        strobe = 0;
        placee = false;
        if (type == Type.LYRE) {
            Display b = entiteFaisceau();
            if (b != null) montrer(b, null);
        } else supprimerFaisceau();
    }

    void supprimerFaisceau() {
        Display b = entiteFaisceau();
        if (b != null) b.remove();
        faisceau = null;
    }

    /** Recrée le faisceau après un changement de style. */
    void refaireFaisceau() {
        if (type != Type.LYRE && type != Type.PAR || plugin == null || entiteFaisceau() == null) return;
        supprimerFaisceau();
        creerFaisceau(allume && visible);
    }

    void changerLongueur(float l) {
        longueur = l;
        Display b = entiteFaisceau();
        if (b != null && plugin != null) appliquerFaisceau(b, 0);
    }

    void changerCouleur(Material m) {
        couleur = m;
        if (type == Type.NEON) {
            if (allume && visible) neon(m);
            return;
        }
        Display b = entiteFaisceau();
        if (b != null && allume && visible) montrer(b, m);
    }

    /**
     * Strobe : on change seulement le bloc affiché (verre ou rien), sans toucher à la transformation,
     * pour ne pas interrompre un mouvement en cours.
     */
    void appliquerVisibilite(LumieresPlugin plugin) {
        this.plugin = plugin;
        if (type == Type.NEON) {
            neon(visible ? couleur : null);
            return;
        }
        Display b = entiteFaisceau();
        if (b != null) montrer(b, allume && visible ? couleur : null);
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
