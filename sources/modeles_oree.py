"""Orée du chemin interdit : cheval de frise, barricade de planches, panneau d'interdiction."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import modeles_couronne as mc
from modeles_grotte import B, T

VANILLA = {"rondin": "minecraft:block/spruce_log", "rondin_bout": "minecraft:block/spruce_log_top",
           "pieu": "minecraft:block/stripped_spruce_log", "planche": "minecraft:block/spruce_planks",
           "planche_sombre": "minecraft:block/dark_oak_planks", "clou": "minecraft:block/iron_block"}


def panneau_texture(w=128, h=64, g=7):
    r = np.random.default_rng(g)
    y, x = np.mgrid[0:h, 0:w]
    grain = 0.82 + 0.1 * np.sin(x / 2.3 + np.sin(y / 5) * 2) + 0.05 * r.normal(0, 1, (h, w))
    planche = (y // 16) % 2
    c = np.array([86, 64, 42], float)[None, None] * (grain * (0.92 + 0.08 * planche))[..., None]
    c[(y % 16) == 0] *= 0.45                                    # joints entre planches
    im = Image.fromarray(np.dstack([np.clip(c, 0, 255).astype(np.uint8), np.full((h, w), 255, np.uint8)]))
    d = ImageDraw.Draw(im)
    gros = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 17)
    petit = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 9)
    for texte, police, yy, col in (("PASSAGE", gros, 5, (150, 20, 16)), ("INTERDIT", gros, 26, (150, 20, 16)),
                                   ("par ordre du Consulat", petit, 50, (226, 214, 190))):
        tw = d.textlength(texte, font=police)
        d.text(((w - tw) / 2, yy), texte, font=police, fill=col + (255,))
    a = np.array(im)
    # peinture écaillée
    ecaille = r.random((h, w)) < 0.12
    peint = (a[..., 0] > 120) & (a[..., 1] < 60) | (a[..., 0] > 200)
    a[ecaille & peint, :3] = (a[ecaille & peint, :3] * 0.5).astype(np.uint8)
    for k in range(5):                                          # coulures de peinture rouge
        xx = int(r.uniform(20, w - 20))
        y0 = 44
        a[y0:y0 + int(r.uniform(3, 9)), xx, :3] = (120, 16, 14)
    return a


def cheval_de_frise():
    mc.EL.clear()
    B([-12, 7, 6.5], [28, 10, 9.5], "rondin", faces=("north", "south", "up", "down"))
    B([-12, 7, 6.5], [-12, 10, 9.5], "rondin_bout", faces=("west",))
    B([28, 7, 6.5], [28, 10, 9.5], "rondin_bout", faces=("east",))
    for i, x in enumerate((-9, -2.5, 4, 10.5, 17, 23.5)):
        for a in (45, -45):
            rot = {"angle": a, "axis": "x", "origin": [x, 8.5, 8]}
            B([x - 0.9, 0.2, 7.1], [x + 0.9, 16.2, 8.9], "pieu", rot)
            B([x - 0.55, 16.2, 7.45], [x + 0.55, 18.4, 8.55], "pieu", rot)       # pointe taillée
            B([x - 0.25, 18.4, 7.75], [x + 0.25, 19.6, 8.25], "pieu", rot)
        B([x - 1.1, 7.6, 6.2], [x + 1.1, 9.4, 9.8], "corde")                  # ligature
    return list(mc.EL)


def barricade():
    mc.EL.clear()
    for x in (-10, 25):
        B([x - 1.2, 0, 7], [x + 1.2, 22 if x < 0 else 19, 9.4], "rondin")
    planches = ((3.5, 0, "planche"), (10.5, 22.5, "planche_sombre"), (17, -22.5, "planche"))
    for y, a, t in planches:
        rot = {"angle": a, "axis": "z", "origin": [7.5, y + 1.5, 6.5]} if a else None
        x0, x1 = (-13, 28) if not a else (-8, 23)
        B([x0, y, 6], [x1, y + 3, 7], t, rot)
        for x in (-10, 25):
            if not a:
                B([x - 0.3, y + 1.2, 5.6], [x + 0.3, y + 1.8, 6], "clou")
    B([-6, 0, 3], [6, 0.6, 5], "planche", {"angle": 22.5, "axis": "y", "origin": [0, 0, 4]})   # planche tombée
    B([-13, 13.6, 7.8], [28, 14.2, 8.4], "corde")                                             # corde tendue
    return list(mc.EL)


def panneau():
    mc.EL.clear()
    B([7, 0, 8], [9, 26, 10], "rondin")
    B([-4, 14, 7], [20, 26, 8], "planche", faces=("south", "up", "down", "east", "west"))
    B([-4, 14, 7], [20, 26, 7], "panneau", faces=("north",), uv_plein=True)
    for x in (-3, 18.4):
        for y in (14.8, 24.6):
            B([x, y, 6.6], [x + 0.6, y + 0.6, 7], "clou")
    return list(mc.EL)


MODELES = {"cheval_de_frise": cheval_de_frise, "barricade": barricade, "panneau": panneau}
NOMS = {"cheval_de_frise": "Cheval de frise (3 blocs, face au chemin)",
        "barricade": "Barricade de planches (3 blocs, face au chemin)",
        "panneau": "Panneau « Passage interdit » (face au chemin)"}
