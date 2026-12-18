"""Sceau de la Charge (v2), assorti à la couronne et au sceptre v2. Plus petit que l'ancien (~75 %).
Matrice ronde à l'emblème gravé dessous, tambour orné de l'emblème en relief, manche émaillé, nœud aux émeraudes,
fleuron au rubis."""
import json, math
import numpy as np
from PIL import Image, ImageDraw
import modeles_couronne as mc

NS = "wozorfoz"
TEX = ["or_fin", "or_sombre", "velours", "rubis", "emeraude", "perle", "sceau_empreinte",
       "emb_fond", "emb_engrenage", "emb_engrenage_flanc", "emb_anneau", "emb_anneau_flanc",
       "emb_moyeu", "emb_moyeu_flanc"]
C = 8.0


def empreinte(n=64, ss=4):
    """Face gravée de la matrice : engrenage et anneaux en creux dans l'or."""
    N = n * ss
    m = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(m)
    c = N / 2
    d.ellipse([0, 0, N, N], fill=1)
    d.ellipse([c - 0.9 * c, c - 0.9 * c, c + 0.9 * c, c + 0.9 * c], fill=2)   # filet
    d.ellipse([c - 0.86 * c, c - 0.86 * c, c + 0.86 * c, c + 0.86 * c], fill=1)
    g = Image.new("L", (N, N), 0)
    mc._engrenage(ImageDraw.Draw(g), c)
    a = np.array(m)
    a[np.array(g) > 0] = 3
    d2 = ImageDraw.Draw(Image.fromarray(a))
    r = np.hypot(*(np.mgrid[0:N, 0:N] - c)) / c
    a[r < 0.29] = 3
    a = np.array(Image.fromarray(a).resize((n, n), Image.NEAREST))
    base = mc.tex_or(n, n).astype(float)
    col = base.copy()
    col[a == 2] *= 0.55
    col[a == 3] *= 0.62      # gravure plus sombre
    out = np.zeros((n, n, 4), np.uint8)
    out[..., :3] = np.clip(col, 0, 255)
    out[..., 3] = (a > 0) * 255
    return out


def B(f, t, tex, rot=None, faces=mc.FACES):
    return mc.box(f, t, tex, rot, faces=faces)


def rond(y0, y1, r, tex):
    """Section ronde en escalier (sans rotation) centrée sur l'axe."""
    for (a, b) in ((r, 0.45 * r), (0.45 * r, r), (0.82 * r, 0.82 * r)):
        B([C - a, y0, C - b], [C + a, y1, C + b], tex)


def construire():
    mc.EL.clear()
    # --- matrice (galette) avec la face gravée dessous
    rond(0.0, 0.9, 3.3, "or_sombre")
    mc.box([C - 3.25, -0.02, C - 3.25], [C + 3.25, -0.02, C + 3.25], "sceau_empreinte", faces=("down",), uvs={"down": ("sceau_empreinte", [0, 0, 16, 16])})
    rond(0.9, 1.2, 3.45, "or_fin")                      # filet
    # --- tambour orné
    rond(1.2, 3.0, 2.9, "or_fin")
    rond(3.0, 3.3, 3.05, "or_sombre")
    # perles autour du tambour
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        mc.cube((C + 3.05 * math.cos(a), 2.1, C + 3.05 * math.sin(a)), 0.5, "perle")
    # emblème en relief, devant et derrière
    cy, D = 2.1, 1.05
    for (z, face, sens) in ((C - 2.9, "north", -1), (C + 2.9, "south", 1)):
        B([C - D, cy - D, min(z, z + sens * 0.15)], [C + D, cy + D, max(z, z + sens * 0.15)], "or_sombre")
        z0 = z + sens * 0.16
        B([C - D, cy - D, z0], [C + D, cy + D, z0], "emb_fond", faces=(face,))
        for (a, b, nom) in ((0.0, 0.1, "emb_engrenage"), (0.1, 0.18, "emb_anneau"), (0.18, 0.27, "emb_moyeu")):
            for i in range(3):
                zz = z0 + sens * (a + (b - a) * i / 3)
                B([C - D, cy - D, zz], [C + D, cy + D, zz], nom + "_flanc", faces=(face,))
            zz = z0 + sens * b
            B([C - D, cy - D, zz], [C + D, cy + D, zz], nom, faces=(face,))
    # --- col et manche émaillé rouge à bagues d'or
    rond(3.3, 4.0, 1.6, "or_fin")
    rond(4.0, 4.5, 1.15, "or_sombre")
    rond(4.5, 7.4, 0.95, "velours")
    for y in (5.2, 6.2):
        rond(y, y + 0.22, 1.02, "or_fin")
    # --- nœud aux émeraudes
    rond(7.4, 8.9, 1.35, "or_fin")
    for (x, z) in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        if x == 0:
            lo, hi = [C - 0.35, 7.8, C + z * 1.35 - (0.25 if z < 0 else 0)], [C + 0.35, 8.5, C + z * 1.35 + (0.25 if z > 0 else 0)]
        else:
            lo, hi = [C + x * 1.35 - (0.25 if x < 0 else 0), 7.8, C - 0.35], [C + x * 1.35 + (0.25 if x > 0 else 0), 8.5, C + 0.35]
        B(lo, hi, "emeraude")
    rond(8.9, 9.3, 0.9, "or_sombre")
    # --- poignée bombée et fleuron au rubis
    rond(9.3, 10.9, 1.45, "or_fin")
    rond(10.9, 11.3, 1.0, "or_sombre")
    for (dx, dz) in ((-0.55, 0), (0.55, 0), (0, -0.55), (0, 0.55)):   # griffes
        B([C + dx - 0.15, 11.3, C + dz - 0.15], [C + dx + 0.15, 12.1, C + dz + 0.15], "or_fin")
    B([C - 0.5, 11.35, C - 0.5], [C + 0.5, 12.25, C + 0.5], "rubis")


ECHELLE = 1.12


def _echelle(k):
    for e in mc.EL:
        for key in ("from", "to"):
            p = e[key]
            e[key] = [round(C + (p[0] - C) * k, 3), round(p[1] * k, 3), round(C + (p[2] - C) * k, 3)]


def modele(ancien_display):
    construire()
    _echelle(ECHELLE)
    tx = {k: f"{NS}:item/couronne/{k}" for k in TEX}
    tx["particle"] = f"{NS}:item/couronne/or_fin"
    return {"credit": "Empire Consulaire de Wozorfoz", "textures": tx, "elements": list(mc.EL),
            "display": ancien_display}


def generer(assets):
    Image.fromarray(empreinte()).save(f"{assets}/textures/item/couronne/sceau_empreinte.png")
    chemin = f"{assets}/models/item/sceau.json"
    ancien = json.load(open(chemin))["display"]
    m = modele(ancien)
    with open(chemin, "w", encoding="utf-8") as fh:
        json.dump(m, fh, indent=1, ensure_ascii=False)
    return m
