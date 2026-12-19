# rotations (rx, ry, rz) en degrés. Tronc et tête : rz < 0 = vers l'avant/le bas.
# Membres (pendent vers le bas) : rz > 0 = vers l'avant.
_REPAS = {"tronc": (0, 0, -38), "tete": (0, 0, -30), "cuisse_g": (0, 0, -30), "cuisse_d": (0, 0, -24),
          "jambe_g": (0, 0, 45), "jambe_d": (0, 0, 40), "bras_g": (0, 0, 62), "bras_d": (0, 0, 52),
          "avbras_g": (0, 0, 28), "avbras_d": (0, 0, 36)}
POSES = {
    "repos": {},
    "repas": _REPAS,
    "morsure": dict(_REPAS, tronc=(0, 0, -44), tete=(0, 0, -42), bras_g=(0, 0, 66), bras_d=(0, 0, 58)),
    "arrache": dict(_REPAS, tronc=(0, -8, -34), tete=(0, 18, -14), bras_g=(0, 0, 58), bras_d=(0, 0, 50)),
    "debout": {"tronc": (0, 0, 14), "tete": (0, 0, 16), "bras_g": (0, 0, -6), "bras_d": (0, 0, -6),
               "avbras_g": (0, 0, 8), "avbras_d": (0, 0, 8)},
    "bond": {"tronc": (0, 0, -60), "tete": (0, 0, 30), "bras_g": (0, 0, 115), "bras_d": (0, 0, 100),
             "avbras_g": (0, 0, 15), "avbras_d": (0, 0, 25), "cuisse_g": (0, 0, -40), "cuisse_d": (0, 0, -15),
             "jambe_g": (0, 0, 25), "jambe_d": (0, 0, 35)},
}
