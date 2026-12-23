package fr.wozorfoz.ecrans;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.entity.ItemFrame;
import org.bukkit.entity.Player;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

/** Un mur de cartes : sa position, son contenu actuel et les joueurs qui le voient. */
final class Ecran {
    final String nom;
    final String monde;
    final int x, y, z;       // bloc support de la carte en haut à gauche (mur, sol ou plafond)
    final BlockFace face;    // direction vers laquelle l'écran regarde (UP : au sol, DOWN : au plafond)
    final BlockFace haut;    // direction du haut de l'image (UP pour un mur, point cardinal au sol et au plafond)
    final boolean mat;       // cadres ordinaires, éclairés par la salle, au lieu de cadres lumineux
    final int colonnes, lignes;
    final int premierId;

    /** Carte de la réserve montrée par chaque case (null tant que rien n'a été affiché). */
    Reserve.Case[] cases;
    /** Cadres posés dans le monde, retrouvés au besoin. */
    private final ItemFrame[] cadres;
    private final Reserve.Case[] posees;
    /** Ticks de retard pris pour laisser passer un autre écran ; rattrapés sur l'image suivante. */
    private int retard;
    private static final int RETARD_MAX = 3;
    Visuel visuel;
    int image;
    int compte;
    boolean boucle;
    boolean lecture;
    Set<UUID> spectateurs = new HashSet<>();
    /** Distance d'envoi propre à cet écran (0 : valeur de config.yml). */
    int portee;

    /** Dernier contenu demandé, remis au redémarrage : nom du visuel, ou "#noir". */
    String memoire;
    boolean memoireBoucle = true;

    Ecran(String nom, String monde, int x, int y, int z, BlockFace face, BlockFace haut, boolean mat,
          int colonnes, int lignes, int premierId) {
        this.nom = nom;
        this.monde = monde;
        this.x = x;
        this.y = y;
        this.z = z;
        this.face = face;
        this.haut = face.getModY() == 0 ? BlockFace.UP : haut == null ? BlockFace.NORTH : haut;
        this.mat = mat;
        this.colonnes = colonnes;
        this.lignes = lignes;
        this.premierId = premierId;
        this.cadres = new ItemFrame[colonnes * lignes];
        this.posees = new Reserve.Case[colonnes * lignes];
    }

    int tuiles() {
        return colonnes * lignes;
    }

    /** Droite de l'écran, vue par un spectateur placé en face. */
    BlockFace droite() {
        return droite(face, haut);
    }

    /** Produit vectoriel regard x haut, le regard étant l'opposé de la face. */
    static BlockFace droite(BlockFace face, BlockFace haut) {
        int rx = -face.getModX(), ry = -face.getModY(), rz = -face.getModZ();
        int hx = haut.getModX(), hy = haut.getModY(), hz = haut.getModZ();
        int dx = ry * hz - rz * hy, dz = rx * hy - ry * hx;
        if (dx == 1) return BlockFace.EAST;
        if (dx == -1) return BlockFace.WEST;
        return dz == 1 ? BlockFace.SOUTH : BlockFace.NORTH;
    }

    /**
     * Rotation de la carte dans son cadre, en quarts de tour horaires vus par le spectateur.
     * Sans rotation, le haut d'une carte est au nord quand elle est au sol, au sud quand elle est au plafond.
     */
    int quartsCarte() {
        return switch (face) {
            case UP -> switch (haut) { case EAST -> 1; case SOUTH -> 2; case WEST -> 3; default -> 0; };
            case DOWN -> switch (haut) { case EAST -> 1; case NORTH -> 2; case WEST -> 3; default -> 0; };
            default -> 0;
        };
    }

    /** Bloc (vide) où se trouve le cadre de la tuile donnée. */
    Block blocCadre(World w, int tuile) {
        int c = tuile % colonnes, r = tuile / colonnes;
        return w.getBlockAt(x, y, z).getRelative(droite(), c).getRelative(haut.getOppositeFace(), r).getRelative(face);
    }

    Location centre(World w) {
        return w.getBlockAt(x, y, z).getRelative(droite(), colonnes / 2)
                .getRelative(haut.getOppositeFace(), lignes / 2).getLocation().add(0.5, 0.5, 0.5);
    }

    String type() {
        return face == BlockFace.UP ? "sol" : face == BlockFace.DOWN ? "plafond" : "mur";
    }

    /** Affiche un visuel depuis sa première image. */
    void afficher(Visuel v, boolean enBoucle, EcransPlugin plugin) {
        visuel = v;
        boucle = enBoucle;
        image = -1;
        retard = 0;
        lecture = true;
        avancer(plugin);
    }

    /** Remplit tout l'écran d'une couleur unie. */
    void remplir(Tuile unie, EcransPlugin plugin) {
        Tuile[] im = new Tuile[tuiles()];
        java.util.Arrays.fill(im, unie);
        lecture = false;
        visuel = null;
        montrer(im, plugin);
    }

    /** Appelé à chaque tick : n'a de travail que si une animation est en cours. */
    void tick(EcransPlugin plugin) {
        if (lecture && --compte <= 0) avancer(plugin);
    }

    private void avancer(EcransPlugin plugin) {
        int suivante = image + 1;
        if (suivante >= visuel.nbImages()) {
            if (!boucle) {
                lecture = false;
                return;
            }
            suivante = 0;
        }
        Tuile[] im = visuel.images[suivante];
        // trop de cartes neuves pour ce tick : cet écran passe au suivant
        if (retard < RETARD_MAX && !plugin.reserver(im)) {
            retard++;
            compte = 1;
            return;
        }
        montrer(im, plugin);
        image = suivante;
        compte = Math.max(1, visuel.delais[suivante] - retard);
        retard = 0;
        if (visuel.nbImages() == 1) lecture = false;
    }

    /** Envoie les cartes que les joueurs n'ont pas encore, puis les pose dans les cadres. */
    private void montrer(Tuile[] im, EcransPlugin plugin) {
        Reserve reserve = plugin.reserve();
        Reserve.Case[] avant = cases, apres = new Reserve.Case[im.length];
        for (int t = 0; t < im.length; t++) apres[t] = reserve.prendre(im[t]);
        cases = apres;
        for (UUID id : spectateurs) {
            Player j = Bukkit.getPlayer(id);
            if (j == null) continue;
            for (int t = 0; t < apres.length; t++) {
                if (avant == null || avant[t] != apres[t]) reserve.envoyer(j, apres[t]);
            }
        }
        World w = Bukkit.getWorld(monde);
        for (int t = 0; t < apres.length; t++) {
            if (w != null && (avant == null || avant[t] != apres[t])) poserCarte(w, t, plugin);
        }
        if (avant != null) for (Reserve.Case c : avant) reserve.rendre(c);
    }

    /** Remet la bonne carte dans chaque cadre chargé (cadres reposés, zone rechargée, redémarrage). */
    void verifierCadres(EcransPlugin plugin) {
        World w = cases == null ? null : Bukkit.getWorld(monde);
        if (w != null) for (int t = 0; t < cases.length; t++) poserCarte(w, t, plugin);
    }

    private void poserCarte(World w, int t, EcransPlugin plugin) {
        ItemFrame f = cadres[t];
        if (f == null || !f.isValid()) {
            f = plugin.trouverCadre(this, blocCadre(w, t));
            cadres[t] = f;
            posees[t] = null;
            if (f == null) return;
        }
        if (posees[t] == cases[t]) return;
        f.setItem(cases[t].carte, false);
        posees[t] = cases[t];
    }

    /** Remet les numéros de carte d'origine, sans contenu : l'écran ne dépend plus de la réserve. */
    void libererCadres() {
        for (int t = 0; t < cadres.length; t++) {
            if (cadres[t] != null && cadres[t].isValid()) cadres[t].setItem(EcransPlugin.carte(premierId + t), false);
        }
    }

    /** Reprend le contenu d'un autre écran de même taille (déplacement de la scène). */
    void reprendre(Ecran e) {
        cases = e.cases;
        visuel = e.visuel;
        image = e.image;
        compte = e.compte;
        boucle = e.boucle;
        lecture = e.lecture;
        memoire = e.memoire;
        memoireBoucle = e.memoireBoucle;
        portee = e.portee;
    }

    /** L'écran disparaît : ses cartes peuvent resservir. */
    void rendreCartes(EcransPlugin plugin) {
        lecture = false;
        if (cases != null) for (Reserve.Case c : cases) plugin.reserve().rendre(c);
        cases = null;
    }
}
