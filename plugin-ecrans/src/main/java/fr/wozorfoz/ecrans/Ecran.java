package fr.wozorfoz.ecrans;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.entity.Player;

import java.util.ArrayList;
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
    final int x, y, z;       // bloc du mur derrière la carte en haut à gauche
    final BlockFace face;    // direction vers laquelle l'écran regarde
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

    /** Dernier contenu demandé, remis au redémarrage : nom du visuel, ou "#noir". */
    String memoire;
    boolean memoireBoucle = true;

    private final Map<Patch, Object> cache = new IdentityHashMap<>();
    private Visuel cacheDe;

    Ecran(String nom, String monde, int x, int y, int z, BlockFace face, int colonnes, int lignes, int premierId) {
        this.nom = nom;
        this.monde = monde;
        this.x = x;
        this.y = y;
        this.z = z;
        this.face = face;
        this.colonnes = colonnes;
        this.lignes = lignes;
        this.premierId = premierId;
    }

    int tuiles() {
        return colonnes * lignes;
    }

    /** Droite de l'écran, vue par un spectateur placé en face. */
    BlockFace droite() {
        BlockFace regard = face.getOppositeFace();
        int dx = -regard.getModZ(), dz = regard.getModX();
        if (dx == 1) return BlockFace.EAST;
        if (dx == -1) return BlockFace.WEST;
        return dz == 1 ? BlockFace.SOUTH : BlockFace.NORTH;
    }

    /** Bloc (vide) où se trouve le cadre de la tuile donnée. */
    Block blocCadre(World w, int tuile) {
        int c = tuile % colonnes, r = tuile / colonnes;
        return w.getBlockAt(x, y, z).getRelative(droite(), c).getRelative(BlockFace.DOWN, r).getRelative(face);
    }

    Location centre(World w) {
        return w.getBlockAt(x, y, z).getRelative(droite(), colonnes / 2)
                .getRelative(BlockFace.DOWN, lignes / 2).getLocation().add(0.5, 0.5, 0.5);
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

    /** Envoie l'image complète à un joueur qui vient d'arriver à portée. */
    void envoyerTout(Player joueur, EcransPlugin plugin) {
        if (toile == null) return;
        for (int t = 0; t < tuiles(); t++) {
            Patch complet = new Patch(t, 0, 0, 128, 128, toile[t].clone());
            plugin.paquets().envoyer(joueur, plugin.paquets().creer(premierId + t, complet));
        }
    }

    private void appliquer(List<Patch> changes) {
        for (Patch p : changes) p.appliquer(toile[p.tuile()]);
    }

    private void envoyer(List<Patch> changes, boolean garderEnCache, EcransPlugin plugin) {
        if (changes.isEmpty() || spectateurs.isEmpty()) return;
        List<Player> joueurs = new ArrayList<>(spectateurs.size());
        for (UUID id : spectateurs) {
            Player p = Bukkit.getPlayer(id);
            if (p != null) joueurs.add(p);
        }
        if (joueurs.isEmpty()) return;
        for (Patch p : changes) {
            Object paquet = garderEnCache
                    ? cache.computeIfAbsent(p, k -> plugin.paquets().creer(premierId + k.tuile(), k))
                    : plugin.paquets().creer(premierId + p.tuile(), p);
            for (Player j : joueurs) plugin.paquets().envoyer(j, paquet);
        }
    }
}
