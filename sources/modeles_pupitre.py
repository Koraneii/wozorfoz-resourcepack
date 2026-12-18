"""Pupitre d'activation (v2), assorti aux insignes v2 : caisson d'acajou, pilastres d'or, panneaux de velours
encadrés, emblème de l'Empire en relief devant et derrière, corniche ciselée, coussin de velours sur le dessus
(le bouton reste visible au centre)."""
import json, math
import numpy as np
from PIL import Image
import modeles_couronne as mc

NS = "wozorfoz"
TEX = ["or_fin", "or_sombre", "frise", "velours", "rubis", "saphir", "perle", "acajou",
       "emb_fond", "emb_engrenage", "emb_engrenage_flanc", "emb_anneau", "emb_anneau_flanc",
       "emb_moyeu", "emb_moyeu_flanc"]
CHEMIN_TEX = {k: f"{NS}:item/couronne/{k}" for k in TEX}


def acajou(n=32):
    rng = np.random.default_rng(7)
    y, x = np.mgrid[0:n, 0:n]
    ondule = x / n * 2 * math.pi * 4 + 1.2 * np.sin(y / n * 2 * math.pi * 1.5) + rng.normal(0, 0.08, (n, n))
    veine = np.sin(ondule)
    f = 0.9 + 0.08 * veine - 0.22 * (veine > 0.92) + 0.04 * rng.normal(0, 1, (n, n))
    c = np.array([118, 62, 36], float) * f[..., None]
    out = np.zeros((n, n, 4), np.uint8)
    out[..., :3] = np.clip(c, 0, 255)
    out[..., 3] = 255
    return out


def B(f, t, tex, rot=None, faces=mc.FACES, uvs=None):
    return mc.box(f, t, tex, rot, faces=faces, uvs=uvs)


def anneau(y0, y1, a, b, tex, uvs=None):
    """Bandeau horizontal faisant le tour (4 boîtes) entre les demi-côtés a (extérieur) et b (intérieur)."""
    lo, hi = 8 - a, 8 + a
    li, hi2 = 8 - b, 8 + b
    B([lo, y0, lo], [hi, y1, li], tex, uvs=uvs)
    B([lo, y0, hi2], [hi, y1, hi], tex, uvs=uvs)
    B([lo, y0, li], [li, y1, hi2], tex, uvs=uvs)
    B([hi2, y0, li], [hi, y1, hi2], tex, uvs=uvs)


def sur_face(cote, u, v, prof):
    """(u horizontal 0..16 vu de face, v hauteur, prof = distance vers l'extérieur depuis le plan du caisson)."""
    e = -0.1 - prof
    if cote == "n":
        return (16 - u, v, e)
    if cote == "s":
        return (u, v, 16 - e)
    if cote == "w":
        return (e, v, u)
    return (16 - e, v, 16 - u)


def plaque(cote, u0, v0, u1, v1, p0, p1, tex, faces=mc.FACES, uvs=None):
    a = sur_face(cote, u0, v0, p0)
    b = sur_face(cote, u1, v1, p1)
    lo = [min(a[i], b[i]) for i in range(3)]
    hi = [max(a[i], b[i]) for i in range(3)]
    return B(lo, hi, tex, faces=faces, uvs=uvs)


FACE_DE = {"n": "north", "s": "south", "w": "west", "e": "east"}


def construire():
    mc.EL.clear()
    # --- caisson d'acajou
    B([-0.1, 1.6, -0.1], [16.1, 14.4, 16.1], "acajou")
    # --- socle mouluré
    anneau(0.0, 0.8, 8.55, 7.6, "or_sombre")
    B([-0.2, 0.0, -0.2], [16.2, 0.8, 16.2], "acajou", faces=("down",))
    anneau(0.8, 1.6, 8.25, 7.6, "acajou")
    anneau(1.6, 1.9, 8.45, 7.6, "or_fin")
    # --- corniche : filet, acajou, frise ciselée
    anneau(14.1, 14.4, 8.45, 7.6, "or_fin")
    anneau(14.4, 15.3, 8.25, 7.6, "acajou")
    fr = ("frise", [0, 0, 16, 16])
    anneau(15.3, 16.1, 8.6, 6.8, "or_sombre", uvs={k: fr for k in ("north", "south", "east", "west")})
    # --- dessus : coussin de velours bordé d'un galon d'or (le bouton se pose au centre)
    B([1.2, 15.6, 1.2], [14.8, 16.25, 14.8], "velours")
    anneau(16.1, 16.4, 6.85, 6.45, "or_fin")
    # --- pilastres d'or aux quatre coins
    for (cx, cz) in ((-0.1, -0.1), (16.1, -0.1), (-0.1, 16.1), (16.1, 16.1)):
        B([cx - 0.8, 1.9, cz - 0.8], [cx + 0.8, 2.7, cz + 0.8], "or_sombre")       # base
        B([cx - 0.6, 2.7, cz - 0.6], [cx + 0.6, 13.3, cz + 0.6], "or_fin")          # fût
        for y in (5.0, 8.0, 11.0):
            B([cx - 0.68, y, cz - 0.68], [cx + 0.68, y + 0.25, cz + 0.68], "or_sombre")  # bagues
        B([cx - 0.85, 13.3, cz - 0.85], [cx + 0.85, 14.1, cz + 0.85], "or_sombre")  # chapiteau
    # --- panneaux de velours encadrés d'or sur les 4 côtés
    for c in "nswe":
        plaque(c, 2.6, 3.6, 13.4, 12.4, 0.0, 0.12, "velours")
        # cadre (4 baguettes)
        plaque(c, 2.0, 3.0, 14.0, 3.6, 0.0, 0.3, "or_fin")
        plaque(c, 2.0, 12.4, 14.0, 13.0, 0.0, 0.3, "or_fin")
        plaque(c, 2.0, 3.6, 2.6, 12.4, 0.0, 0.3, "or_fin")
        plaque(c, 13.4, 3.6, 14.0, 12.4, 0.0, 0.3, "or_fin")
        # filet intérieur
        plaque(c, 3.1, 4.1, 12.9, 4.3, 0.1, 0.2, "or_sombre")
        plaque(c, 3.1, 11.7, 12.9, 11.9, 0.1, 0.2, "or_sombre")
        plaque(c, 3.1, 4.3, 3.3, 11.7, 0.1, 0.2, "or_sombre")
        plaque(c, 12.7, 4.3, 12.9, 11.7, 0.1, 0.2, "or_sombre")
        # rosettes perlées aux coins du cadre
        for (u, v) in ((2.3, 3.3), (13.7, 3.3), (2.3, 12.7), (13.7, 12.7)):
            x, y, z = sur_face(c, u, v, 0.45)
            mc.cube((x, y, z), 0.55, "perle")

    # --- emblème de l'Empire en relief, devant (nord) et derrière (sud)
    cy, R, D = 8.0, 2.55, 2.75
    for c in "ns":
        face = FACE_DE[c]
        sens = -1 if c == "n" else 1
        zf = -0.1 if c == "n" else 16.1
        z_a, z_b = zf + sens * 0.12, zf + sens * 0.5
        lo, hi = min(z_a, z_b), max(z_a, z_b)
        B([8 - R, cy - R, lo], [8 + R, cy + R, hi], "or_sombre")
        B([8 - R, cy - R, lo + 0.02], [8 + R, cy + R, hi - 0.02], "or_sombre",
          {"angle": 45, "axis": "z", "origin": [8, cy, (lo + hi) / 2]})
        z0 = z_b + sens * 0.02

        def plan(z, tex):
            B([8 - D, cy - D, z], [8 + D, cy + D, z], tex, faces=(face,))
        plan(z0, "emb_fond")
        for (a, b, nom) in ((0.0, 0.2, "emb_engrenage"), (0.2, 0.38, "emb_anneau"), (0.38, 0.58, "emb_moyeu")):
            for i in range(4):
                plan(z0 + sens * (a + (b - a) * i / 4), nom + "_flanc")
            plan(z0 + sens * b, nom)
        for k in range(8):
            a = 2 * math.pi * k / 8 + math.pi / 8
            mc.cube((8 + 3.05 * math.cos(a), cy + 3.05 * math.sin(a), z_b), 0.55, "perle")
        for (x, y) in ((8, cy + 2.85), (8, cy - 2.85), (8 - 2.85, cy), (8 + 2.85, cy)):
            B([x - 0.38, y - 0.38, lo - 0.05], [x + 0.38, y + 0.38, hi + 0.05], "rubis")

    # --- côtés (est, ouest) : losange d'or serti d'un saphir
    for c in "we":
        x0 = -0.1 if c == "w" else 16.1
        sens = -1 if c == "w" else 1
        a, b = x0 + sens * 0.12, x0 + sens * 0.45
        lo, hi = min(a, b), max(a, b)
        B([lo, 8 - 1.9, 8 - 1.9], [hi, 8 + 1.9, 8 + 1.9], "or_fin", {"angle": 45, "axis": "x", "origin": [(lo + hi) / 2, 8, 8]})
        B([lo - 0.05, 8 - 1.3, 8 - 1.3], [hi + 0.05, 8 + 1.3, 8 + 1.3], "or_sombre", {"angle": 45, "axis": "x", "origin": [(lo + hi) / 2, 8, 8]})
        a2 = x0 + sens * 0.75
        lo2, hi2 = min(b, a2), max(b, a2)
        B([lo2, 8 - 0.8, 8 - 0.8], [hi2, 8 + 0.8, 8 + 0.8], "saphir")
        for (dy, dz) in ((2.9, 0), (-2.9, 0), (0, 2.9), (0, -2.9)):
            mc.cube((b, 8 + dy, 8 + dz), 0.5, "perle")


def modele(ancien_display):
    construire()
    mc.EL[:] = [e for e in mc.EL if e]
    tx = {k: (f"{NS}:item/pupitre/acajou" if k == "acajou" else CHEMIN_TEX[k]) for k in TEX}
    tx["particle"] = f"{NS}:item/couronne/or_fin"
    return {"credit": "Empire Consulaire de Wozorfoz", "textures": tx, "elements": list(mc.EL),
            "display": ancien_display}


def generer(assets):
    import os
    os.makedirs(f"{assets}/textures/item/pupitre", exist_ok=True)
    Image.fromarray(acajou()).save(f"{assets}/textures/item/pupitre/acajou.png")
    chemin = f"{assets}/models/item/pupitre.json"
    ancien = json.load(open(chemin))["display"]
    m = modele(ancien)
    with open(chemin, "w", encoding="utf-8") as fh:
        json.dump(m, fh, indent=1, ensure_ascii=False)
    return m
