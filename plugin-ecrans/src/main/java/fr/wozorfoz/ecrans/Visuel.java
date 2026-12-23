package fr.wozorfoz.ecrans;

import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.Set;

/** Visuel déjà converti pour une taille d'écran donnée : pour chaque image, la tuile de chaque case. */
final class Visuel {
    final String nom;
    final int colonnes;
    final int lignes;
    final Tuile[][] images; // une tuile qui revient est le même objet
    final int[] delais;     // en ticks

    Visuel(String nom, int colonnes, int lignes, Tuile[][] images, int[] delais) {
        this.nom = nom;
        this.colonnes = colonnes;
        this.lignes = lignes;
        this.images = images;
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
        Set<Tuile> uniques = Collections.newSetFromMap(new IdentityHashMap<>());
        for (Tuile[] image : images) Collections.addAll(uniques, image);
        return uniques.size() * 16_400L;
    }
}
