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

# marche voûtée (un pas par seconde) et course (foulée rapide) : bras opposés aux jambes
def _miroir(p):
    q = {}
    for k, v in p.items():
        if k.endswith("_g"):
            q[k[:-2] + "_d"] = (-v[0], -v[1], v[2])
        elif k.endswith("_d"):
            q[k[:-2] + "_g"] = (-v[0], -v[1], v[2])
        else:
            q[k] = v
    return q


POSES["marche_a"] = {"tronc": (0, 0, -16), "tete": (0, 0, -10),
                     "cuisse_g": (0, 0, 28), "jambe_g": (0, 0, -12), "cuisse_d": (0, 0, -14), "jambe_d": (0, 0, -6),
                     "bras_g": (6, 0, -14), "avbras_g": (0, 0, 14), "main_g": (0, 0, 10),
                     "bras_d": (-6, 0, 18), "avbras_d": (0, 0, 22), "main_d": (0, 0, 12)}
POSES["marche_b"] = _miroir(POSES["marche_a"])
POSES["course_a"] = {"tronc": (0, 0, -38), "tete": (0, 0, 18),
                     "cuisse_g": (0, 0, 62), "jambe_g": (0, 0, -70), "cuisse_d": (0, 0, -34), "jambe_d": (0, 0, -42),
                     "bras_g": (8, 0, -40), "avbras_g": (0, 0, 60), "main_g": (0, 0, 10),
                     "bras_d": (-8, 0, 70), "avbras_d": (0, 0, 35), "main_d": (0, 0, -10)}
POSES["course_b"] = _miroir(POSES["course_a"])


def ajuster(pose, parts, poser):
    """adapte une pose à un modèle donné : rien ne passe sous le sol (tête relevée, épaules corrigées)."""
    import copy
    pose = copy.deepcopy(pose)

    def mini(p, os_):
        W, _ = poser(p, parts)
        from wendigo_os import bas
        return min(bas(W, parts, o) for o in os_ if parts.get(o))

    rx, ry, rz = pose.get("tete", (0, 0, 0))
    tr = pose.get("tronc", (0, 0, 0))
    for dt in range(0, 31, 3):                       # buste un peu moins plongé si la tête seule ne suffit pas
        pose["tronc"] = (tr[0], tr[1], tr[2] + dt)
        k = 0
        pose["tete"] = (rx, ry, rz)
        while mini(pose, ["tete", "machoire"]) < 0.3 and k < 36:
            k += 2
            pose["tete"] = (rx, ry, rz + k)
        if mini(pose, ["tete", "machoire"]) >= 0.3:
            break
    for c in ("g", "d"):
        chaine = ["bras_" + c, "avbras_" + c, "main_" + c]
        if mini(pose, chaine) >= -0.05:
            continue
        b = pose.get("bras_" + c, (0, 0, 0))
        meilleur = None
        for d in sorted(range(-70, 71), key=abs):
            pose["bras_" + c] = (b[0], b[1], b[2] + d)
            if mini(pose, chaine) >= -0.05:
                meilleur = d
                break
        pose["bras_" + c] = (b[0], b[1], b[2] + (meilleur or 0))
    return pose

# mâchoire (os à part, rz < 0 = ouverte) : entrouverte au repos, béante pour mordre, bondir et courir
MACHOIRE = {"repos": -12, "repas": -8, "morsure": -40, "arrache": -26, "debout": -16, "bond": -42,
            "marche_a": -10, "marche_b": -14, "course_a": -30, "course_b": -24}
for _n, _a in MACHOIRE.items():
    POSES[_n]["machoire"] = (0, 0, _a)

# mastication : la pose du repas, mâchoire grande ouverte ; dans l'antre elle alterne avec « repas » (mâchoire presque fermée)
POSES["mache"] = dict(POSES["repas"], machoire=(0, 0, -28))

# saisie (près de la porte) : dressé dans le dos de sa proie, bras levés vers l'avant, griffes ouvertes, gueule béante
POSES["saisir"] = dict(POSES["debout"], tronc=(0, 0, -14), tete=(0, 0, -12), machoire=(0, 0, -42),
                       bras_g=(10, 0, 85), avbras_g=(0, 0, 25), main_g=(0, 0, -10),
                       bras_d=(-10, 0, 75), avbras_d=(0, 0, 30), main_d=(0, 0, -15))
