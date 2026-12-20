package fr.wozorfoz.ecrans;

/**
 * Visuel déjà converti pour une taille d'écran donnée.
 * On garde la première image complète, puis seulement les différences entre images :
 * diffs[i] fait passer de l'image i-1 à l'image i, et diffs[0] de la dernière à la première (boucle).
 */
final class Visuel {
    final String nom;
    final int colonnes;
    final int lignes;
    final byte[][] premiere;
    final Patch[][] diffs;
    final int[] delais; // en ticks

    Visuel(String nom, int colonnes, int lignes, byte[][] premiere, Patch[][] diffs, int[] delais) {
        this.nom = nom;
        this.colonnes = colonnes;
        this.lignes = lignes;
        this.premiere = premiere;
        this.diffs = diffs;
        this.delais = delais;
    }

    int nbImages() {
        return delais.length;
    }

    static String cle(String nom, int colonnes, int lignes) {
        return nom.toLowerCase(java.util.Locale.ROOT) + "@" + colonnes + "x" + lignes;
    }

    /** Taille approximative en mémoire, en octets. */
    long poids() {
        long total = (long) premiere.length * 128 * 128;
        for (Patch[] image : diffs) {
            if (image == null) continue;
            for (Patch p : image) total += p.data().length + 32;
        }
        return total;
    }
}
