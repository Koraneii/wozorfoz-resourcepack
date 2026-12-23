package fr.wozorfoz.ecrans;

/**
 * Rectangle modifié d'une tuile (une carte de 128 x 128).
 * data contient largeur x hauteur octets de couleur, ligne par ligne.
 */
record Patch(int tuile, int x, int y, int largeur, int hauteur, byte[] data) {
}
