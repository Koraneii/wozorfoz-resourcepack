package fr.wozorfoz.ecrans;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.entity.Player;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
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

    /** Contenu affiché, tuile par tuile (null tant que rien n'a été affiché). */
    byte[][] toile;
    Visuel visuel;
    int image;
    int compte;
    boolean boucle;
    boolean lecture;
    Set<UUID> spectateurs = new HashSet<>();
    /** Distance d'envoi propre à cet écran (0 : valeur de config.yml). */
    int portee;
    /** Change à chaque modification du contenu ; recus : version déjà complète chez un joueur sorti de portée. */
    long version;
    Map<UUID, Long> recus = new HashMap<>();

    /** Dernier contenu demandé, remis au redémarrage : nom du visuel, ou "#noir". */
    String memoire;
    boolean memoireBoucle = true;

    private final Map<Patch, Object> cache = new IdentityHashMap<>();
    private Visuel cacheDe;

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

    /** Affiche un visuel depuis sa première image ; n'envoie que ce qui change à l'écran. */
    void afficher(Visuel v, boolean enBoucle, EcransPlugin plugin) {
        if (toile == null) toile = new byte[tuiles()][128 * 128];
        List<Patch> changes = new ArrayList<>();
        for (int t = 0; t < tuiles(); t++) {
            Patch p = Convertisseur.differenceTuile(t, toile[t], v.premiere[t]);
            if (p != null) changes.add(p);
        }
        appliquer(changes);
        envoyer(changes, false, plugin);
        if (cacheDe != v) {
            cache.clear();
            cacheDe = v;
        }
        visuel = v;
        image = 0;
        compte = v.delais[0];
        boucle = enBoucle;
        lecture = v.nbImages() > 1;
    }

    /** Remplit tout l'écran d'une couleur unie. */
    void remplir(byte couleur, EcransPlugin plugin) {
        if (toile == null) toile = new byte[tuiles()][128 * 128];
        byte[] uni = new byte[128 * 128];
        java.util.Arrays.fill(uni, couleur);
        List<Patch> changes = new ArrayList<>();
        for (int t = 0; t < tuiles(); t++) {
            Patch p = Convertisseur.differenceTuile(t, toile[t], uni);
            if (p != null) changes.add(p);
        }
        appliquer(changes);
        envoyer(changes, false, plugin);
        lecture = false;
        visuel = null;
    }

    /** Appelé à chaque tick : n'a de travail que si une animation est en cours. */
    void tick(EcransPlugin plugin) {
        if (!lecture || --compte > 0) return;
        int suivante = image + 1;
        if (suivante >= visuel.nbImages()) {
            if (!boucle) {
                lecture = false;
                return;
            }
            suivante = 0;
        }
        List<Patch> changes = List.of(visuel.diffs[suivante]);
        appliquer(changes);
        envoyer(changes, true, plugin);
        image = suivante;
        compte = visuel.delais[suivante];
    }

    /** Envoie une tuile complète, dans son état du moment. */
    void envoyerTuile(Player joueur, int t, EcransPlugin plugin) {
        if (toile == null) return;
        plugin.paquets().envoyer(joueur, plugin.paquets().creer(premierId + t, new Patch(t, 0, 0, 128, 128, toile[t].clone())));
    }

    private void appliquer(List<Patch> changes) {
        if (!changes.isEmpty()) version++;
        for (Patch p : changes) p.appliquer(toile[p.tuile()]);
    }

    private void envoyer(List<Patch> changes, boolean garderEnCache, EcransPlugin plugin) {
        if (changes.isEmpty() || spectateurs.isEmpty()) return;
        List<Object> paquets = new ArrayList<>(changes.size());
        for (Patch p : changes) {
            paquets.add(garderEnCache
                    ? cache.computeIfAbsent(p, k -> plugin.paquets().creer(premierId + k.tuile(), k))
                    : plugin.paquets().creer(premierId + p.tuile(), p));
        }
        plugin.diffuser(this, paquets);
    }

    /** Remet une image déjà préparée à tous les joueurs à portée. */
    void remettre(List<Object> paquets, EcransPlugin plugin) {
        for (UUID id : spectateurs) {
            Player j = Bukkit.getPlayer(id);
            if (j != null) for (Object paquet : paquets) plugin.paquets().envoyer(j, paquet);
        }
    }
}
