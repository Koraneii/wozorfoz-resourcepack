package fr.wozorfoz.facade;

/** Des lumières commandées ensemble : mode, niveau et avancement du fondu. */
final class Groupe {
    final String nom;
    String mode;                                    // auto, on ou off
    int niveau;                                     // 0 à 15
    boolean veut;                                   // doit être allumé
    double prog;                                    // 0 éteint, 1 allumé
    double duree = 3;                               // secondes du fondu en cours
    Double prochaineDuree;                          // durée demandée pour le prochain changement seulement

    Groupe(String nom, String mode, int niveau) {
        this.nom = nom;
        this.mode = mode;
        this.niveau = niveau;
    }

    boolean enFondu() {
        return prog != (veut ? 1 : 0);
    }

    void avancer(int ticks) {
        double pas = duree <= 0 ? 1 : ticks / (duree * 20);
        prog = veut ? Math.min(1, prog + pas) : Math.max(0, prog - pas);
    }

    /** Niveau de lumière d'un point qui vaut `n` à pleine puissance. */
    int lumiere(int n) {
        if (prog <= 0 || niveau <= 0) return 0;
        return (int) Math.max(0, Math.min(15, Math.round(n * niveau / 15.0 * prog)));
    }
}
