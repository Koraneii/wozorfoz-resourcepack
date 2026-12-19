# rotations (rx, ry, rz) en degrés. Tronc et tête : rz < 0 = vers l'avant/le bas.
# Membres (pendent vers le bas) : rz > 0 = vers l'avant ; coude/poignet : rz < 0 replie vers l'arrière.
_REPAS = {"tronc": (0, 0, -38), "tete": (0, 0, -30), "cuisse_g": (0, 0, -30), "cuisse_d": (0, 0, -24),
          "jambe_g": (0, 0, 45), "jambe_d": (0, 0, 40),
          "bras_g": (8, 0, 30), "bras_d": (-8, 0, 22), "avbras_g": (0, 0, 62), "avbras_d": (0, 0, 70),
          "main_g": (0, 0, -20), "main_d": (0, 0, -28)}
POSES = {
    "repos": {"bras_g": (0, 0, 6), "bras_d": (0, 0, 4), "avbras_g": (0, 0, 14), "avbras_d": (0, 0, 10),
              "main_g": (0, 0, 12), "main_d": (0, 0, 8)},
    "repas": _REPAS,
    # morsure : il plonge, la main gauche plaque la carcasse, la droite griffe
    "morsure": dict(_REPAS, tronc=(0, 0, -44), tete=(0, 0, -42), bras_g=(8, 0, 40), avbras_g=(0, 0, 58),
                    main_g=(0, 0, -45), bras_d=(-10, 0, 12), avbras_d=(0, 0, 88), main_d=(0, 0, 25)),
    # arrachage : torsion du cou, le bras droit tire en arrière, coude haut
    "arrache": dict(_REPAS, tronc=(0, -8, -34), tete=(0, 18, -14), bras_g=(8, 0, 34), avbras_g=(0, 0, 55),
                    bras_d=(-14, 0, -12), avbras_d=(0, 0, 105), main_d=(0, 0, 40)),
    "debout": {"tronc": (0, 0, 14), "tete": (0, 0, 16), "bras_g": (4, 0, 10), "bras_d": (-4, 0, 6),
               "avbras_g": (0, 0, 38), "avbras_d": (0, 0, 30), "main_g": (0, 0, 30), "main_d": (0, 0, 22)},
    "bond": {"tronc": (0, 0, -60), "tete": (0, 0, 30), "bras_g": (14, 0, 138), "bras_d": (-14, 0, 124),
             "avbras_g": (0, 0, -18), "avbras_d": (0, 0, -8), "main_g": (0, 0, -30), "main_d": (0, 0, -22),
             "cuisse_g": (0, 0, -40), "cuisse_d": (0, 0, -15), "jambe_g": (0, 0, 25), "jambe_d": (0, 0, 35)},
}
