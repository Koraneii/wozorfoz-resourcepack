"""Lutrin de discours (v2), assorti au pupitre v2 : acajou, or, velours, emblème en relief en façade,
pupitre de lecture incliné bordé d'or, deux micros à tête dorée. Même orientation que l'ancien
(façade public = +z, l'orateur se tient côté -z)."""
import json, math
import numpy as np
from PIL import Image
import modeles_couronne as mc
import modeles_pupitre as mp

NS = "wozorfoz"
TEX = ["or_fin", "or_sombre", "frise", "velours", "rubis", "perle", "acajou", "metal",
       "emb_fond", "emb_engrenage", "emb_engrenage_flanc", "emb_anneau", "emb_anneau_flanc",
       "emb_moyeu", "emb_moyeu_flanc"]


def metal(n=16):
    rng = np.random.default_rng(3)
    v = 38 + rng.normal(0, 5, (n, n))
    out = np.zeros((n, n, 4), np.uint8)
    out[..., 0] = np.clip(v, 0, 255)
    out[..., 1] = np.clip(v, 0, 255)
    out[..., 2] = np.clip(v + 4, 0, 255)
    out[..., 3] = 255
    return out


B = mp.B
PENTE = {"angle": -22.5, "axis": "x", "origin": [8, 8, 8]}


def construire():
    mc.EL.clear()
    # --- socle
    mp.anneau(0.0, 0.8, 8.12, 7.4, "or_sombre")
    B([-0.05, 0.0, -0.05], [16.05, 0.8, 16.05], "acajou", faces=("down",))
    B([-0.08, 0.8, -0.08], [16.08, 2.05, 16.08], "acajou")
    mp.anneau(2.05, 2.3, 8.15, 7.6, "or_fin")
    # --- corps et façade
    B([1.8, 2.3, 1.8], [14.2, 13.4, 13.2], "acajou")
    B([1.4, 2.3, 13.2], [14.6, 15.9, 14.3], "acajou")
    B([1.25, 15.6, 13.05], [14.75, 16.1, 14.5], "or_sombre")                 # corniche de façade
    # pilastres d'or de la façade
    for x in (1.5, 14.5):
        B([x - 0.55, 2.3, 13.95], [x + 0.55, 3.0, 14.75], "or_sombre")
        B([x - 0.4, 3.0, 14.05], [x + 0.4, 15.0, 14.65], "or_fin")
        for y in (6.0, 9.5, 13.0):
            B([x - 0.47, y, 14.0], [x + 0.47, y + 0.25, 14.7], "or_sombre")
        B([x - 0.6, 15.0, 13.9], [x + 0.6, 15.6, 14.8], "or_sombre")
    # panneau de velours encadré
    zf = 14.3
    B([2.9, 3.6, zf], [13.1, 14.9, zf + 0.1], "velours")
    for (a, b, c, d) in ((2.4, 3.1, 13.6, 3.6), (2.4, 14.9, 13.6, 15.4), (2.4, 3.6, 2.9, 14.9), (13.1, 3.6, 13.6, 14.9)):
        B([a, b, zf], [c, d, zf + 0.3], "or_fin")
    for (a, b, c, d) in ((3.4, 4.1, 12.6, 4.3), (3.4, 14.2, 12.6, 14.4), (3.4, 4.3, 3.6, 14.2), (12.4, 4.3, 12.6, 14.2)):
        B([a, b, zf + 0.08], [c, d, zf + 0.18], "or_sombre")
    for (x, y) in ((2.65, 3.35), (13.35, 3.35), (2.65, 15.15), (13.35, 15.15)):
        mc.cube((x, y, zf + 0.4), 0.5, "perle")
    # emblème en relief
    cy, R, D = 9.3, 2.55, 2.75
    lo, hi = zf + 0.1, zf + 0.45
    B([8 - R, cy - R, lo], [8 + R, cy + R, hi], "or_sombre")
    B([8 - R, cy - R, lo + 0.02], [8 + R, cy + R, hi - 0.02], "or_sombre",
      {"angle": 45, "axis": "z", "origin": [8, cy, (lo + hi) / 2]})
    z0 = hi + 0.02

    def plan(z, tex):
        B([8 - D, cy - D, z], [8 + D, cy + D, z], tex, faces=("south",))
    plan(z0, "emb_fond")
    for (a, b, nom) in ((0.0, 0.2, "emb_engrenage"), (0.2, 0.38, "emb_anneau"), (0.38, 0.58, "emb_moyeu")):
        for i in range(4):
            plan(z0 + a + (b - a) * i / 4, nom + "_flanc")
        plan(z0 + b, nom)
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        mc.cube((8 + 3.05 * math.cos(a), cy + 3.05 * math.sin(a), hi), 0.55, "perle")
    for (x, y) in ((8, cy + 2.85), (8, cy - 2.85), (8 - 2.85, cy), (8 + 2.85, cy)):
        B([x - 0.38, y - 0.38, lo - 0.05], [x + 0.38, y + 0.38, hi + 0.05], "rubis")
    # côtés : panneaux de velours encadrés
    for (x, s) in ((1.8, -1), (14.2, 1)):
        a, b = (x - 0.1, x) if s < 0 else (x, x + 0.1)
        B([a, 4.0, 3.2], [b, 11.8, 12.0], "velours")
        a2, b2 = (x - 0.3, x) if s < 0 else (x, x + 0.3)
        for (y0, z0_, y1, z1) in ((3.5, 2.7, 4.0, 12.5), (11.8, 2.7, 12.3, 12.5), (4.0, 2.7, 11.8, 3.2), (4.0, 12.0, 11.8, 12.5)):
            B([a2, y0, z0_], [b2, y1, z1], "or_fin")

    # --- pupitre de lecture incliné
    B([-0.05, 11.95, 2.95], [16.05, 16.0, 16.05], "acajou", PENTE)
    # bordure d'or sur le plateau + cuir (velours) au centre
    B([1.0, 15.95, 3.9], [15.0, 16.1, 15.2], "velours", PENTE)
    for (a, b, c, d) in ((-0.2, 2.75, 16.2, 3.9), (-0.2, 15.2, 16.2, 16.2), (-0.2, 3.9, 1.0, 15.2), (15.0, 3.9, 16.2, 15.2)):
        B([a, 15.95, b], [c, 16.2, d], "or_fin", PENTE)
    # frise ciselée sur la tranche avant et les côtés du plateau
    fr = ("frise", [0, 0, 16, 16])
    B([-0.15, 12.6, 2.8], [16.15, 15.95, 2.95], "or_sombre", PENTE, uvs={"north": fr})
    B([-0.15, 15.2, 2.95], [-0.05, 15.95, 16.05], "or_fin", PENTE)
    B([16.05, 15.2, 2.95], [16.15, 15.95, 16.05], "or_fin", PENTE)
    # rebord porte-feuilles
    B([1.2, 16.2, 2.85], [14.8, 17.0, 3.45], "or_fin", PENTE)
    for x in (1.6, 14.4):
        mc.box([x - 0.3, 16.25, 2.85], [x + 0.3, 17.1, 3.45], "perle", PENTE,
               uvs={k: ("perle", [0, 0, 16, 16]) for k in mc.FACES})

    # --- micros : tige noire, bras, tête à grille sombre cerclée d'or
    for x in (3.8, 12.2):
        B([x - 0.45, 17.9, 11.35], [x + 0.45, 18.3, 12.25], "or_sombre")      # pied
        B([x - 0.2, 18.3, 11.6], [x + 0.2, 21.4, 12.0], "metal")
        B([x - 0.2, 21.0, 9.6], [x + 0.2, 21.4, 11.9], "metal")
        B([x - 0.45, 20.75, 8.75], [x + 0.45, 21.65, 9.75], "metal")          # tête
        B([x - 0.5, 20.7, 9.45], [x + 0.5, 21.7, 9.7], "or_fin")              # bague
        B([x - 0.35, 20.85, 8.5], [x + 0.35, 21.55, 8.75], "or_fin")          # grille avant


def modele(ancien_display):
    construire()
    tx = {k: mp.CHEMIN_TEX.get(k, "") for k in TEX}
    tx["acajou"] = f"{NS}:item/pupitre/acajou"
    tx["metal"] = f"{NS}:item/pupitre/metal"
    tx["particle"] = f"{NS}:item/pupitre/acajou"
    return {"credit": "Empire Consulaire de Wozorfoz", "textures": tx, "elements": list(mc.EL),
            "display": ancien_display}


def generer(assets):
    Image.fromarray(metal()).save(f"{assets}/textures/item/pupitre/metal.png")
    chemin = f"{assets}/models/item/lutrin.json"
    ancien = json.load(open(chemin))["display"]
    m = modele(ancien)
    with open(chemin, "w", encoding="utf-8") as fh:
        json.dump(m, fh, indent=1, ensure_ascii=False)
    return m
