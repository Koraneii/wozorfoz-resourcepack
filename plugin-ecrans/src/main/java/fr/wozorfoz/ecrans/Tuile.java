package fr.wozorfoz.ecrans;

import java.util.Arrays;

/** Contenu d'une carte (128 x 128 couleurs), jamais modifié : deux tuiles identiques partagent la même carte. */
final class Tuile {
    final byte[] data;
    private final int empreinte;

    Tuile(byte[] data) {
        this.data = data;
        this.empreinte = Arrays.hashCode(data);
    }

    static Tuile unie(byte couleur) {
        byte[] d = new byte[128 * 128];
        Arrays.fill(d, couleur);
        return new Tuile(d);
    }

    @Override
    public int hashCode() {
        return empreinte;
    }

    @Override
    public boolean equals(Object o) {
        return this == o || o instanceof Tuile t && t.empreinte == empreinte && Arrays.equals(t.data, data);
    }
}
