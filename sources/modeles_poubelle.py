"""Poubelle de réception : fût laqué bordeaux cerclé d'or, couvercle bombé doré à volet, petit emblème de l'Empire."""
import json, math, os
import numpy as np
from PIL import Image
import modeles_couronne as mc

NS = "wozorfoz"
C = 8.0
TEX = ["or_fin", "or_sombre", "laque", "metal",
       "emb_fond", "emb_engrenage", "emb_engrenage_flanc", "emb_anneau", "emb_anneau_flanc", "emb_moyeu", "emb_moyeu_flanc"]


def laque(n=32):
    y, x = np.mgrid[0:n, 0:n] / n
    f = 0.85 + 0.35 * np.exp(-((x - 0.3) ** 2) / 0.004) + 0.12 * np.exp(-((x - 0.7) ** 2) / 0.01)
    f = f + np.random.default_rng(5).normal(0, 0.02, (n, n))
    c = np.array([104, 16, 26], float) * f[..., None]
    out = np.zeros((n, n, 4), np.uint8)
    out[..., :3] = np.clip(c, 0, 255)
    out[..., 3] = 255
    return out


def B(f, t, tex, rot=None, faces=mc.FACES):
    return mc.box(f, t, tex, rot, faces=faces)


def rond(y0, y1, r, tex):
    for (a, b) in ((r, 0.45 * r), (0.45 * r, r), (0.82 * r, 0.82 * r)):
        B([C - a, y0, C - b], [C + a, y1, C + b], tex)


def construire():
    mc.EL.clear()
    rond(0.0, 0.8, 4.7, "or_sombre")          # pied
    rond(0.8, 10.6, 4.3, "laque")             # fût
    for y in (1.3, 9.8):
        rond(y, y + 0.4, 4.45, "or_fin")      # cerclages
    rond(10.6, 11.2, 4.65, "or_fin")          # bord
    rond(11.2, 12.4, 4.2, "or_fin")           # couvercle bombé
    rond(12.4, 13.2, 3.2, "or_fin")
    rond(13.2, 13.7, 2.0, "or_sombre")
    B([C - 0.5, 13.7, C - 0.5], [C + 0.5, 14.5, C + 0.5], "or_fin")   # bouton
    # volet basculant à l'avant (nord) : ouverture sombre et plaque dorée
    B([C - 2.0, 11.35, C - 4.3], [C + 2.0, 12.35, C - 3.6], "metal")
    B([C - 1.85, 11.9, C - 4.38], [C + 1.85, 12.35, C - 4.28], "or_sombre")
    # petit emblème de l'Empire sur le fût, côté volet
    cy, D = 5.6, 1.35
    z = C - 4.3
    B([C - 1.2, cy - 1.2, z - 0.12], [C + 1.2, cy + 1.2, z + 0.05], "or_sombre")
    z0 = z - 0.14

    def plan(zz, tex):
        B([C - D, cy - D, zz], [C + D, cy + D, zz], tex, faces=("north",))
    plan(z0, "emb_fond")
    for (a, b, nom) in ((0.0, 0.08, "emb_engrenage"), (0.08, 0.15, "emb_anneau"), (0.15, 0.22, "emb_moyeu")):
        for i in range(2):
            plan(z0 - (a + (b - a) * i / 2), nom + "_flanc")
        plan(z0 - b, nom)


def modele():
    construire()
    tx = {k: f"{NS}:item/couronne/{k}" for k in TEX}
    tx["laque"] = f"{NS}:item/pupitre/laque"
    tx["metal"] = f"{NS}:item/pupitre/metal"
    tx["particle"] = f"{NS}:item/pupitre/laque"
    return {"credit": "Empire Consulaire de Wozorfoz", "textures": tx, "elements": list(mc.EL),
            "display": {"fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
                        "gui": {"rotation": [25, 45, 0], "translation": [0, 0, 0], "scale": [0.62, 0.62, 0.62]},
                        "ground": {"translation": [0, 2, 0], "scale": [0.4, 0.4, 0.4]},
                        "firstperson_righthand": {"rotation": [0, 45, 0], "scale": [0.4, 0.4, 0.4]},
                        "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.375, 0.375, 0.375]}}}


def generer(assets):
    os.makedirs(f"{assets}/textures/item/pupitre", exist_ok=True)
    Image.fromarray(laque()).save(f"{assets}/textures/item/pupitre/laque.png")
    m = modele()
    with open(f"{assets}/models/item/poubelle.json", "w", encoding="utf-8") as fh:
        json.dump(m, fh, indent=1, ensure_ascii=False)
    with open(f"{assets}/items/poubelle.json", "w", encoding="utf-8") as fh:
        json.dump({"model": {"type": "minecraft:model", "model": f"{NS}:item/poubelle"}}, fh, indent=1)
    return m
