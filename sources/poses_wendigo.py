# Wendigo = un homme décharné en train de se transformer : articulations humaines.
# Tronc/tête : rz < 0 = se penche en avant. Membres (pendent) : rz > 0 = vers l'avant.
# Genou humain : la jambe ne plie que vers l'arrière (rz < 0). Coude : l'avant-bras ne plie que vers l'avant (rz > 0).
# Les pieds restent à plat tout seuls.
POSES = {
    # debout, voûté : épaules tombantes, cou tendu en avant, bras ballants légèrement fléchis
    "repos": {"tronc": (0, 0, -8), "tete": (0, 0, -10), "cuisse_g": (0, 0, 6), "cuisse_d": (0, 0, 2),
              "jambe_g": (0, 0, -10), "jambe_d": (0, 0, -6),
              "bras_g": (4, 0, 6), "bras_d": (-4, 0, 4), "avbras_g": (0, 0, 16), "avbras_d": (0, 0, 12),
              "main_g": (0, 0, 10), "main_d": (0, 0, 8)},
    # accroupi sur sa proie comme un homme affamé : squat profond, une main plaque la carcasse,
    # l'autre porte un lambeau à la bouche
    "repas": {"tronc": (0, 0, -42), "tete": (0, 0, -18),
              "cuisse_g": (0, 0, 95), "cuisse_d": (0, 0, 80), "jambe_g": (0, 0, -125), "jambe_d": (0, 0, -115),
              "bras_g": (6, 0, 55), "avbras_g": (0, 0, 20), "main_g": (0, 0, 20),
              "bras_d": (-14, 0, 35), "avbras_d": (0, 0, 120), "main_d": (0, 0, 30), "_main_sol": ["g"]},
    # il plonge la tête dans la carcasse, les deux mains la maintiennent au sol
    "morsure": {"tronc": (0, 0, -50), "tete": (0, 0, -32),
                "cuisse_g": (0, 0, 100), "cuisse_d": (0, 0, 88), "jambe_g": (0, 0, -128), "jambe_d": (0, 0, -120),
                "bras_g": (8, 0, 34), "avbras_g": (0, 0, 22), "main_g": (0, 0, 35),
                "bras_d": (-8, 0, 28), "avbras_d": (0, 0, 30), "main_d": (0, 0, 35), "_main_sol": ["g", "d"]},
    # il se redresse à moitié et arrache : tête rejetée de côté, le bras tire en arrière
    "arrache": {"tronc": (0, 10, -30), "tete": (0, 25, 5),
                "cuisse_g": (0, 0, 92), "cuisse_d": (0, 0, 78), "jambe_g": (0, 0, -122), "jambe_d": (0, 0, -112),
                "bras_g": (6, 0, 58), "avbras_g": (0, 0, 20), "main_g": (0, 0, 20),
                "bras_d": (-20, 0, -20), "avbras_d": (0, 0, 95), "main_d": (0, 0, 35), "_main_sol": ["g"]},
    # dressé de toute sa hauteur, aux aguets : torse bombé, tête inclinée, bras qui pendent le long du corps, un peu écartés
    "debout": {"tronc": (0, 0, 4), "tete": (12, 0, 6), "cuisse_g": (0, 0, 4), "cuisse_d": (0, 0, -2),
               "jambe_g": (0, 0, -6), "jambe_d": (0, 0, -2),
               "bras_g": (7, 0, -5), "bras_d": (-7, 0, -7), "avbras_g": (0, 0, 6), "avbras_d": (0, 0, 4),
               "main_g": (0, 0, 14), "main_d": (0, 0, 10)},
    # bond : la jambe arrière pousse, l'autre se replie, buste jeté en avant, bras tendus griffes ouvertes
    "bond": {"tronc": (0, 0, -50), "tete": (0, 0, 35),
             "cuisse_g": (0, 0, 70), "jambe_g": (0, 0, -90), "cuisse_d": (0, 0, -25), "jambe_d": (0, 0, -15),
             "bras_g": (12, 0, 140), "avbras_g": (0, 0, 10), "main_g": (0, 0, -20),
             "bras_d": (-12, 0, 125), "avbras_d": (0, 0, 15), "main_d": (0, 0, -25)},
}
