"""Sceptre impérial détaillé de Wôzorfôz (v2), assorti à la couronne v2.
Même repère que l'ancien modèle (axe du sceptre en x = z = 0) pour garder les réglages d'affichage.
Réutilise les textures de la couronne (wozorfoz:item/couronne/*)."""
import json, math
import numpy as np
import modeles_couronne as mc

NS = "wozorfoz"
TEX = ["or_fin", "or_sombre", "velours", "rubis", "saphir", "emeraude", "perle",
       "emb_fond", "emb_engrenage", "emb_engrenage_flanc", "emb_anneau", "emb_anneau_flanc",
       "emb_moyeu", "emb_moyeu_flanc"]


def B(f, t, tex, rot=None, faces=mc.FACES):
    return mc.box(f, t, tex, rot, faces=faces)


def carre(y0, y1, r, tex, rot45=False):
    """Section carrée centrée sur l'axe ; rot45 ajoute la même tournée de 45° (section octogonale)."""
    B([-r, y0, -r], [r, y1, r], tex)
    if rot45:
        B([-r, y0, -r], [r, y1, r], tex, {"angle": 45, "axis": "y", "origin": [0, (y0 + y1) / 2, 0]})


def perles_autour(y, r, n=4, s=0.5, decal=0):
    for k in range(n):
        a = 2 * math.pi * k / n + decal
        mc.cube((r * math.cos(a), y, r * math.sin(a)), s, "perle")


def construire():
    mc.EL.clear()
    # --- talon : perle, boule, collerette
    mc.cube((0, -11.9, 0), 0.7, "perle")
    carre(-11.6, -9.9, 0.75, "or_fin")
    carre(-11.35, -10.15, 0.95, "or_fin")
    B([-1.15, -10.9, -1.15], [1.15, -10.6, 1.15], "or_sombre")      # filet
    carre(-9.9, -9.4, 0.75, "or_sombre")

    # --- fût d'or avec bagues ciselées
    carre(-9.4, 14.2, 0.5, "or_fin")
    for y in (-7.4, -4.6, -1.8, 10.6, 12.6):
        carre(y, y + 0.45, 0.72, "or_sombre")
        carre(y + 0.45, y + 0.7, 0.62, "or_fin")

    # --- poignée de velours rouge, fil d'or enroulé, perles aux extrémités
    carre(0.6, 6.8, 0.68, "velours")
    for i in range(6):
        y = 1.05 + i * 1.0
        B([-0.74, y, -0.74], [0.74, y + 0.18, 0.74], "or_fin")
    for y in (0.0, 6.8):
        carre(y, y + 0.6, 0.85, "or_sombre")
    perles_autour(0.3, 0.95, 4, 0.42, math.pi / 4)
    perles_autour(7.1, 0.95, 4, 0.42, math.pi / 4)

    # --- nœud (pommeau médian) octogonal, serti de saphirs
    carre(8.0, 9.9, 0.8, "or_fin")
    carre(8.3, 9.6, 1.0, "or_fin")
    carre(7.6, 8.0, 0.75, "or_sombre")
    carre(9.9, 10.3, 0.75, "or_sombre")
    for (x, z) in ((0, -1.0), (0, 1.0), (-1.0, 0), (1.0, 0)):
        lo = [x - 0.4 if x == 0 else min(x, x * 1.25), 8.5, z - 0.4 if z == 0 else min(z, z * 1.25)]
        hi = [x + 0.4 if x == 0 else max(x, x * 1.25), 9.4, z + 0.4 if z == 0 else max(z, z * 1.25)]
        B(lo, hi, "saphir")

    # --- coupe de feuilles d'acanthe sous le médaillon
    carre(14.2, 14.9, 0.9, "or_sombre")
    carre(14.9, 15.6, 0.7, "or_fin")
    for (axis, sgn) in (("x", -1), ("x", 1), ("z", -1), ("z", 1)):
        # feuille inclinée vers l'extérieur
        if axis == "x":   # feuilles avant / arrière (penchées en z)
            f = [-0.55, 14.6, sgn * 0.75 - 0.15]
            t = [0.55, 16.9, sgn * 0.75 + 0.15]
            rot = {"angle": 22.5 * sgn, "axis": "x", "origin": [0, 14.6, sgn * 0.75]}
        else:             # feuilles gauche / droite (penchées en x)
            f = [sgn * 0.75 - 0.15, 14.6, -0.55]
            t = [sgn * 0.75 + 0.15, 16.9, 0.55]
            rot = {"angle": -22.5 * sgn, "axis": "z", "origin": [sgn * 0.75, 14.6, 0]}
        B(f, t, "or_fin", rot)
    carre(15.6, 16.6, 0.45, "or_fin")   # col qui porte le médaillon

    # --- médaillon de l'Empire à deux faces, en relief, cerclé de perles
    cy, R, D = 19.45, 2.65, 2.85
    B([-R, cy - R, -0.45], [R, cy + R, 0.45], "or_sombre")
    B([-R, cy - R, -0.43], [R, cy + R, 0.43], "or_sombre", {"angle": 45, "axis": "z", "origin": [0, cy, 0]})

    def plan(z, tex, face):
        B([-D, cy - D, z], [D, cy + D, z], tex, faces=(face,))

    for (sens, face) in ((-1, "north"), (1, "south")):
        z0 = 0.47 * sens
        plan(z0, "emb_fond", face)
        for (a, b, nom) in ((0.0, 0.2, "emb_engrenage"), (0.2, 0.38, "emb_anneau"), (0.38, 0.58, "emb_moyeu")):
            for i in range(4):
                plan(z0 + sens * (a + (b - a) * i / 4), nom + "_flanc", face)
            plan(z0 + sens * b, nom, face)
    # perles du cerclage
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        mc.cube((3.15 * math.cos(a), cy + 3.15 * math.sin(a), 0), 0.6, "perle")
    # rubis aux quatre points cardinaux du cadre
    for (x, y) in ((0, cy + 2.95), (0, cy - 2.95), (-2.95, cy), (2.95, cy)):
        B([x - 0.38, y - 0.38, -0.55], [x + 0.38, y + 0.38, 0.55], "rubis")

    # --- globe crucifère au sommet (assorti à la couronne)
    carre(22.3, 23.0, 0.6, "or_sombre")
    oy = 24.15
    B([-1.05, oy - 1.05, -1.05], [1.05, oy + 1.05, 1.05], "or_fin")
    B([-0.88, oy - 1.2, -0.88], [0.88, oy + 1.2, 0.88], "or_fin")
    B([-1.05, oy - 1.05, -1.05], [1.05, oy + 1.05, 1.05], "or_fin", {"angle": 45, "axis": "y", "origin": [0, oy, 0]})
    B([-1.2, oy - 0.22, -1.2], [1.2, oy + 0.22, 1.2], "or_sombre")
    B([-0.22, oy - 1.15, -1.2], [0.22, oy + 1.15, 1.2], "or_sombre")
    yc = oy + 1.2
    B([-0.32, yc, -0.32], [0.32, yc + 2.6, 0.32], "or_fin")
    B([-1.1, yc + 1.5, -0.32], [1.1, yc + 2.05, 0.32], "or_fin")
    B([-0.4, yc + 1.42, -0.42], [0.4, yc + 2.13, 0.42], "rubis")


def modele(ancien_display):
    construire()
    tx = {k: f"{NS}:item/couronne/{k}" for k in TEX}
    tx["particle"] = f"{NS}:item/couronne/or_fin"
    return {"credit": "Empire Consulaire de Wozorfoz", "textures": tx,
            "elements": list(mc.EL), "display": ancien_display}


def generer(assets):
    chemin = f"{assets}/models/item/sceptre.json"
    ancien = json.load(open(chemin))["display"]
    m = modele(ancien)
    with open(chemin, "w", encoding="utf-8") as fh:
        json.dump(m, fh, indent=1, ensure_ascii=False)
    return m
