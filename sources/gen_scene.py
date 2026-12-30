"""Matériel de scène du concert (décors 3D) : modèles du resource pack + datapack wz_scene.

Les modèles sont décrits en « pixels réels » (16 = 1 bloc), face avant vers +z (vers le joueur qui pose),
origine au centre du bloc barrière, y = 0 au bas du bloc. L'export les ramène dans les limites des modèles
Minecraft (-16..32) avec un facteur d'échelle repris dans l'affichage « fixed ».

Usage : python3 sources/gen_scene.py   (depuis la racine du dépôt)
"""
import json
import math
import os
import shutil
import zipfile

import numpy as np
from PIL import Image

NS = "wozorfoz"
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(RACINE, "pack", "assets", NS)
DP = "wz_scene"

# ============================================================== textures

def _bruit(n, s, graine):
    return np.random.default_rng(graine).normal(0, s, (n, n))


def _png(arr):
    out = np.zeros(arr.shape[:2] + (4,), np.uint8)
    out[..., :3] = np.clip(arr, 0, 255)
    out[..., 3] = 255
    return out


def tex_noir(n=16):
    v = 30 + _bruit(n, 3, 1)
    return _png(np.stack([v, v, v + 2], -1))


def tex_metal(n=16):
    y, x = np.mgrid[0:n, 0:n]
    v = 62 + 6 * np.sin(x * 1.7) + _bruit(n, 2, 2)
    return _png(np.stack([v, v + 1, v + 4], -1))


def tex_alu(n=16):
    y, x = np.mgrid[0:n, 0:n]
    v = 168 + 10 * np.sin(y * 2.1) + _bruit(n, 4, 3)
    return _png(np.stack([v, v + 2, v + 6], -1))


def tex_grille(n=16):
    y, x = np.mgrid[0:n, 0:n]
    trou = ((x % 2) == 0) & ((y % 2) == 0)
    v = np.where(trou, 12, 46) + _bruit(n, 2, 4)
    return _png(np.stack([v, v, v + 2], -1))


def tex_woofer(n=32):
    y, x = np.mgrid[0:n, 0:n] + 0.5
    r = np.hypot(x - n / 2, y - n / 2) / (n / 2)
    v = np.full((n, n), 34.0)
    v[r < 0.98] = 22
    v[(r < 0.9) & (r > 0.8)] = 48            # suspension
    cone = r < 0.8
    v[cone] = 26 + 14 * (1 - r[cone]) + 4 * np.sin(r[cone] * 40)
    v[r < 0.26] = 58                          # cache-noyau
    v[r < 0.2] = 70
    return _png(np.stack([v, v, v + 3], -1))


def tex_lentille(n=16):
    y, x = np.mgrid[0:n, 0:n] + 0.5
    r = np.hypot(x - n / 2, y - n / 2) / (n / 2)
    c = np.zeros((n, n, 3))
    c[:] = (40, 44, 52)
    verre = r < 0.92
    c[verre] = np.array([150, 190, 230]) * (1 - 0.45 * r[verre, None]) + 30
    reflet = np.hypot(x - n * 0.35, y - n * 0.33) < n * 0.12
    c[reflet] = (245, 250, 255)
    return _png(c)


def tex_leds(n=16):
    y, x = np.mgrid[0:n, 0:n]
    c = np.zeros((n, n, 3))
    c[:] = (18, 18, 22)
    cell = ((x % 4) > 0) & ((y % 16) > 3) & ((y % 16) < 12)
    c[cell] = (225, 235, 255)
    return _png(c)


def tex_ecran(n=16):
    y, x = np.mgrid[0:n, 0:n]
    c = np.zeros((n, n, 3))
    c[:] = (12, 20, 40)
    c[(y > 3) & (y < 6) & (x > 2) & (x < 13)] = (60, 170, 230)
    c[(y > 8) & (y < 10) & (x > 2) & (x < 9)] = (60, 170, 230)
    return _png(c)


def tex_or(n=16):
    v = _bruit(n, 8, 5)
    return _png(np.stack([214 + v, 164 + v, 52 + v * 0.5], -1))


def tex_rouge(n=16):
    v = _bruit(n, 6, 6)
    return _png(np.stack([200 + v, 30 + v * 0.3, 30 + v * 0.3], -1))


def tex_bois(n=16):
    y, x = np.mgrid[0:n, 0:n]
    v = 0.9 + 0.08 * np.sin(x * 0.9 + 1.5 * np.sin(y * 0.4)) + _bruit(n, 0.03, 7)
    return _png(np.stack([110 * v, 78 * v, 50 * v], -1))


def tex_lampe(n=16):
    y, x = np.mgrid[0:n, 0:n] + 0.5
    r = np.hypot(x - n / 2, y - n / 2) / (n / 2)
    c = np.zeros((n, n, 3))
    c[:] = (60, 52, 40)
    verre = r < 0.95
    k = (1 - 0.55 * r[verre])[:, None]
    c[verre] = np.array([255, 236, 190]) * k + np.array([20, 16, 8])
    c[(r < 0.95) & (r > 0.86)] = (150, 140, 120)                  # anneaux de la lentille de Fresnel
    c[(r < 0.6) & (r > 0.54)] = (230, 214, 172)
    return _png(c)


def tex_neon(n=16):
    """Tube de néon : cœur clair et bords plus sombres (blanc, teinté par la couleur de l'objet)."""
    y, x = np.mgrid[0:n, 0:n] + 0.5
    d = np.minimum(np.abs(y - n / 2) / (n / 2), 1)
    v = 255 - 70 * d ** 2
    return _png(np.stack([v, v, v], -1))


def tex_tissu(n=16):
    """Tissu de jupe de scène : molleton noir à plis verticaux."""
    y, x = np.mgrid[0:n, 0:n]
    v = 24 + 9 * np.sin(x * 2 * math.pi / 4) + _bruit(n, 1.5, 9)
    return _png(np.stack([v, v, v + 2], -1))


def tex_panneau_led(n=16):
    """Panneau de LED (façade du DJ booth) : points blancs sur fond sombre, teinté par la couleur."""
    y, x = np.mgrid[0:n, 0:n]
    c = np.full((n, n), 36.0)
    c[((x % 2) == 0) & ((y % 2) == 0)] = 255
    return _png(np.stack([c, c, c], -1))


def _toile(graine, teinte):
    """Face d'un sac de sable : toile de jute tissée, bombée vers le centre, cousue sur un côté."""
    def f(n=32):
        y, x = np.mgrid[0:n, 0:n]
        u, v = (x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1
        k = 1.05 - .20 * np.abs(u) ** 3 - .30 * np.clip(v, 0, 1) ** 1.6 - .10 * np.clip(-v, 0, 1) ** 4
        k = k + .045 * (((x + y) % 2) * 2 - 1) + .035 * np.sin(y * 2.1) + _bruit(n, .03, graine)
        g = _bruit(n // 8, 1, graine + 50)
        k = k + .05 * np.kron(g, np.ones((8, 8)))                       # salissures
        k[:, 2] *= np.where(np.arange(n) % 4 < 2, .72, 1.08)             # couture
        return _png(np.stack([teinte[0] * k, teinte[1] * k, teinte[2] * k], -1))
    return f


def tex_kaki(n=32):
    y, x = np.mgrid[0:n, 0:n]
    v = 1 + _bruit(n, .035, 21) - .10 * (_bruit(n, 1, 22) > 2.1)
    return _png(np.stack([86 * v, 92 * v, 62 * v], -1))


def tex_cuir(n=16):
    v = 1 + _bruit(n, .07, 23)
    return _png(np.stack([92 * v, 56 * v, 32 * v], -1))


def tex_radio_face(n=64):
    """Façade de la radio : cadre vissé, haut-parleur toilé à gauche, plaque de commandes à droite."""
    y, x = np.mgrid[0:n, 0:n]
    v = 1 + _bruit(n, .03, 24)
    c = np.stack([80 * v, 86 * v, 58 * v], -1)
    bord = (x < 2) | (y < 2) | (x > n - 3) | (y > n - 3)
    c[bord] *= .62
    for a in (5, n - 6):                                                 # vis
        for b in (5, n - 6):
            c[np.hypot(x - a, y - b) < 2.1] = (150, 148, 136)
            c[(np.abs(x - a) < 2) & (y == b)] = (70, 68, 60)
    hp = np.hypot((x - 20) / 14.5, (y - 32) / 21) ; toile = hp < 1
    trame = 96 + 26 * (((x // 2 + y // 2) % 2) * 2 - 1) + _bruit(n, 5, 25)
    c[toile] = np.stack([trame * 1.05, trame * .86, trame * .56], -1)[toile]
    c[(hp >= 1) & (hp < 1.13)] = (44, 42, 34)
    for b in (18, 25, 32, 39, 46):                                       # barrettes de protection
        c[(np.abs(y - b) < 1) & toile] = (58, 60, 42)
    pl = (x > 37) & (x < 60) & (y > 30) & (y < 57)
    c[pl] = np.stack([48 * v, 48 * v, 44 * v], -1)[pl]
    for a in (43, 49, 55):                                               # graduations sous les boutons
        c[(x == a) & (y > 51) & (y < 55)] = (214, 206, 176)
    return _png(c)


def tex_cadran(n=32):
    """Cadran éclairé : fond ambré, échelle de fréquences, aiguille rouge."""
    y, x = np.mgrid[0:n, 0:n]
    k = 1 - .28 * np.hypot((x - 16) / 20, (y - 14) / 18) ** 2
    c = np.stack([255 * k, 206 * k, 116 * k], -1)
    c[(y > 7) & (y < np.where(x % 6 == 2, 16, 12)) & (x % 2 == 0) & (x > 1) & (x < 30)] = (84, 46, 16)
    c[(y == 21) & (x > 2) & (x < 29)] = (120, 70, 26)
    c[(np.abs(x - 20) < 1) & (y > 4) & (y < 26)] = (196, 24, 16)
    c[(x < 1) | (y < 2) | (x > n - 2) | (y > n - 3)] = (40, 36, 28)
    return _png(c)


def _gel(teinte, givre, graine):
    """Matière prise dans la glace : couleur éteinte, mouchetée et veinée de givre."""
    def f(n=32):
        y, x = np.mgrid[0:n, 0:n]
        v = 1 + _bruit(n, .05, graine)
        c = np.stack([teinte[0] * v, teinte[1] * v, teinte[2] * v], -1)
        g = np.kron(_bruit(n // 4, 1, graine + 1), np.ones((4, 4))) + _bruit(n, .7, graine + 2) + .9 * np.sin(x * .5 + y * .32)
        k = np.clip((g - givre) * .5, 0, .8)[..., None]
        return _png(c * (1 - k) + np.array([206, 228, 240]) * k)
    return f


def tex_glacon(n=32):
    y, x = np.mgrid[0:n, 0:n]
    v = 1 + _bruit(n, .03, 47) + .07 * np.sin(x * 1.4)
    h = y / n
    return _png(np.stack([(208 - 62 * h) * v, (230 - 34 * h) * v, (246 - 6 * h) * v], -1))


def tex_neige(n=16):
    v = 1 + _bruit(n, .02, 48)
    return _png(np.stack([238 * v, 246 * v, 250 * v], -1))


def tex_velours(n=32):
    """Velours rouge profond, capitonné en losanges."""
    y, x = np.mgrid[0:n, 0:n]
    a, b = np.abs(((x + y) % 16) - 8) / 8, np.abs(((x - y) % 16) - 8) / 8
    v = .74 + .30 * np.minimum(1 - a, 1 - b) ** .5 + _bruit(n, .03, 41)
    return _png(np.stack([150 * v, 20 * v, 26 * v], -1))


def tex_bois_noble(n=32):
    y, x = np.mgrid[0:n, 0:n]
    v = .92 + .09 * np.sin(x * .8 + 1.6 * np.sin(y * .22)) + _bruit(n, .035, 42)
    return _png(np.stack([72 * v, 44 * v, 24 * v], -1))


TEXTURES = {
    "velours": tex_velours, "bois_noble": tex_bois_noble,
    "noir": tex_noir, "metal": tex_metal, "alu": tex_alu, "grille": tex_grille, "woofer": tex_woofer,
    "lentille": tex_lentille, "leds": tex_leds, "ecran": tex_ecran, "or": tex_or, "rouge": tex_rouge,
    "bois": tex_bois, "lampe": tex_lampe, "neon": tex_neon, "panneau_led": tex_panneau_led, "tissu": tex_tissu,
    "sac1": _toile(31, (186, 164, 120)), "sac2": _toile(32, (170, 148, 106)), "sac3": _toile(33, (156, 138, 102)),
    "kaki": tex_kaki, "cuir": tex_cuir, "radio_face": tex_radio_face, "cadran": tex_cadran,
    "gel_brun": (lambda: _gel((84, 58, 44), 1.75, 41)(64)), "gel_orange": (lambda: _gel((222, 128, 46), 2.1, 44)(64)), "glacon": tex_glacon, "neige": tex_neige,
}
PLEINE = {"woofer", "lentille", "ecran", "leds", "lampe", "sac1", "sac2", "sac3", "radio_face", "cadran", "glacon"}
TEINTE = {"neon", "panneau_led"}   # textures teintées par la couleur de teinture de l'objet (néons pilotés par WzLumieres)  # textures posées entières sur la face

# ============================================================== géométrie

FACES = ("north", "south", "east", "west", "up", "down")
EL = []


def _uv(f, t, face):
    x0, y0, z0 = f
    x1, y1, z1 = t
    if face in ("north", "south"):
        u, v = (x0, x1), (16 - y1, 16 - y0)
    elif face in ("east", "west"):
        u, v = (z0, z1), (16 - y1, 16 - y0)
    else:
        u, v = (x0, x1), (z0, z1)

    def ramene(a0, a1):
        span = min(a1 - a0, 16)
        a0 = a0 % 16
        if a0 + span > 16:
            a0 = 16 - span
        return round(a0, 3), round(a0 + span, 3)

    u0, u1 = ramene(*u)
    v0, v1 = ramene(*v)
    return [u0, v0, u1, v1]


def box(f, t, tex, rot=None, avant=None, faces=FACES):
    """Boîte en pixels réels. avant = texture particulière de la face +z (south)."""
    fs = {}
    for k in faces:
        tx = avant if (avant and k == "south") else tex
        d = {"texture": "#" + tx}
        d["uv"] = [0, 0, 16, 16] if tx in PLEINE else _uv(f, t, k)
        if tx in TEINTE:
            d["tintindex"] = 0
        fs[k] = d
    assert fs, "boîte sans face : le jeu refuse tout le modèle"
    e = {"from": list(map(float, f)), "to": list(map(float, t)), "faces": fs}
    if rot:
        e["rotation"] = {"angle": rot[0], "axis": rot[1], "origin": list(map(float, rot[2]))}
    EL.append(e)
    return e


def cyl(c, r, y0, y1, tex, haut=None):
    """Cylindre vertical approché par deux boîtes croisées (octogone)."""
    box([c[0] - r, y0, c[1] - r * 0.42], [c[0] + r, y1, c[1] + r * 0.42], tex)
    box([c[0] - r * 0.42, y0, c[1] - r], [c[0] + r * 0.42, y1, c[1] + r], tex)
    box([c[0] - r * 0.71, y0, c[1] - r * 0.71], [c[0] + r * 0.71, y1, c[1] + r * 0.71], tex,
        rot=(45, "y", (c[0], y0, c[1])))
    if haut:
        box([c[0] - r * 0.6, y1 - 0.01, c[1] - r * 0.6], [c[0] + r * 0.6, y1 + 0.2, c[1] + r * 0.6], haut,
            faces=("up",))


def miroir_y(elements, y_plan):
    """Retourne une copie des éléments symétrisée par rapport au plan y = y_plan (pour les versions suspendues)."""
    out = []
    for e in elements:
        e = json.loads(json.dumps(e))
        f, t = e["from"], e["to"]
        f[1], t[1] = 2 * y_plan - t[1], 2 * y_plan - f[1]
        fs = e["faces"]
        fs["up"], fs["down"] = fs.pop("down", None), fs.pop("up", None)
        e["faces"] = {k: v for k, v in fs.items() if v is not None}
        if "rotation" in e:
            r = e["rotation"]
            r["origin"][1] = 2 * y_plan - r["origin"][1]
            if r["axis"] in ("x", "z"):
                r["angle"] = -r["angle"]
        out.append(e)
    return out


# ============================================================== modèles (pixels réels)

def m_caisson():
    """Caisson de basses 1,5 x 0,9 x 0,9 bloc : deux haut-parleurs de 18 pouces."""
    box([-12, 1, -7], [12, 15, 7], "noir", avant="grille")
    for x0 in (-11, 1):
        box([x0, 2.5, 7], [x0 + 10, 12.5, 7.3], "noir", avant="woofer")
    box([-12.2, 14.8, -7.2], [12.2, 15.2, 7.2], "metal")                 # bordure du dessus
    box([-12.8, 9, -3], [-12, 10, 3], "metal")                           # poignées
    box([12, 9, -3], [12.8, 10, 3], "metal")
    for x in (-10, 8):                                                   # patins
        for z in (-5, 3):
            box([x, 0, z], [x + 2, 1, z + 2], "noir")


def module_line_array(yc, angle, dz):
    """Un module (32 x 12 x 20, soit 2 blocs de large) centré en (0, yc, dz), incliné vers le bas de `angle`."""
    rot = (angle, "x", (0, yc, dz)) if angle else None
    box([-16, yc - 6, dz - 10], [16, yc + 6, dz + 10], "noir", rot=rot, avant="grille")
    box([-16.6, yc - 6, dz - 10], [-16, yc + 6, dz - 3], "metal", rot=rot)    # ferrures d'accroche
    box([16, yc - 6, dz - 10], [16.6, yc + 6, dz - 3], "metal", rot=rot)
    box([-15, yc - 6.3, dz + 9.6], [15, yc - 5.7, dz + 10.2], "metal", rot=rot)  # joint entre modules


def m_line_array():
    """Grappe de 16 modules en J, suspendue sous la barrière : 2 blocs de large, environ 13 blocs de haut."""
    box([-17, -4, -11], [17, 0, 9], "metal")                             # bumper (cadre d'accroche)
    box([-1.5, 0, -1.5], [1.5, 16, 1.5], "metal")                        # élingue dans le bloc
    angles = [0] * 9 + [22.5] * 4 + [45] * 3
    y, dz = -4.0, 0.0
    for a in angles:
        h = 12.0 * math.cos(math.radians(a)) + (2.0 if a == 45 else 0.0)
        module_line_array(y - h / 2, a, dz)
        y -= h
        dz -= 2.5 if a == 22.5 else (5.0 if a == 45 else 0.0)


def m_retour():
    """Retour de scène (enceinte de sol inclinée vers l'artiste)."""
    box([-8, 0, -4.5], [8, 4.5, 4.5], "noir")
    o = (0, 5.5, 0.5)
    box([-7.8, -0.5, -3.5], [7.8, 11.5, 0.5], "noir", rot=(-45, "x", o))
    box([-8, -0.85, -0.75 + 0.5], [8, 11.85, 0.75 + 0.5], "noir", rot=(-45, "x", o), avant="grille")
    box([-8.2, 0, -4.7], [8.2, 0.6, 4.7], "metal")


def tete_lyre():
    """Tête de lyre centrée sur son axe de bascule (0, 0, 0)."""
    box([-4, -4, -4.5], [4, 4, 3.5], "noir")
    box([-3.2, -3.2, 3.5], [3.2, 3.2, 4.2], "noir", avant="lentille")
    box([-4.3, -1, -1], [-4, 1, 1], "metal")
    box([4, -1, -1], [4.3, 1, 1], "metal")
    box([-3, -3, -5.2], [3, 3, -4.5], "grille")                          # ventilation arrière


def m_lyre_socle():
    """Socle et lyre (bras) d'une lyre asservie, posée : axe de bascule à 10 px du sol."""
    box([-6, 0, -5], [6, 4, 5], "noir", avant="ecran")
    box([-2, 4, -2], [2, 5, 2], "metal")
    box([-6, 5, -1.5], [6, 6.5, 1.5], "noir")
    box([-6, 6.5, -1.5], [-4.6, 13, 1.5], "noir")
    box([4.6, 6.5, -1.5], [6, 13, 1.5], "noir")


def m_lyre_tete():
    """Tête de lyre, levée de 22,5° (repos). Son axe de bascule est au centre du modèle (y = 8) :
    elle est posée 2 px plus haut que le socle pour tomber sur l'axe des bras (y = 10)."""
    n0 = len(EL)
    tete_lyre()
    for e in EL[n0:]:
        e["from"][1] += 8
        e["to"][1] += 8
        e["rotation"] = {"angle": -22.5, "axis": "x", "origin": [0.0, 8.0, 0.0]}


def m_par():
    """Projecteur PAR LED sur lyre de fixation, posé."""
    box([-4, 0, -3], [4, 1, 3], "metal")                                 # pied
    box([-4.6, 1, -0.6], [-4, 9, 0.6], "metal")
    box([4, 1, -0.6], [4.6, 9, 0.6], "metal")
    rot = (-22.5, "x", (0, 7, 0))   # posé : vers le haut ; suspendu (retourné) : vers le bas
    box([-3.8, 3.5, -5], [3.8, 10.5, 4], "noir", rot=rot)
    box([-3.2, 4, 4], [3.2, 10, 4.6], "noir", rot=rot, avant="lentille")
    box([-4.2, 3, 4.6], [4.2, 11, 5], "noir", rot=rot, faces=("north", "east", "west", "up", "down"))


def m_laser():
    """Laser de scène : boîtier bas, fente de sortie à l'avant (y = 4), poignée et voyant."""
    box([-6, 0, -5], [6, 0.8, 5], "metal")
    box([-5.5, 0.8, -4.6], [5.5, 6.4, 4.6], "noir")
    box([-4.2, 3, 4.6], [4.2, 5, 5], "ecran", faces=("south",))
    box([-5, 2.4, 4.6], [5, 3, 5.4], "metal")
    box([-5, 5, 4.6], [5, 5.6, 5.4], "metal")
    box([4, 6.4, -4], [5, 6.8, -3], "rouge")
    for x in (-4.6, 3.8):
        box([x, 6.4, -2], [x + 0.8, 8, 2], "metal")


def m_barre_led():
    """Barre LED d'un bloc, posée au sol ou sur la poutre."""
    box([-8, 0, -2], [8, 1, 2], "metal")
    box([-8, 1, -1.5], [8, 3.5, 1.5], "noir", avant="leds")
    box([-8.4, 0, -2], [-8, 4, 2], "metal")
    box([8, 0, -2], [8.4, 4, 2], "metal")


def m_fumee():
    """Machine à fumée avec sa buse vers l'avant et sa poignée."""
    box([-5, 0, -9], [5, 7, 7], "noir")
    box([-5.2, 0, -9.2], [5.2, 0.6, 7.2], "metal")
    box([-1.5, 2, 7], [1.5, 5, 10], "metal")
    box([-1, 2.5, 10], [1, 4.5, 10.4], "noir")
    box([-4, 7, -1], [-3, 10, 1], "metal")
    box([3, 7, -1], [4, 10, 1], "metal")
    box([-4, 9.5, -1], [4, 10.5, 1], "noir")
    box([-4.5, 2, -9.4], [4.5, 6, -9], "noir", faces=("north",))
    box([2, 4.5, 7], [4, 6, 7.2], "rouge")                               # voyant


def m_lance_flammes():
    """Projecteur de flammes (pyrotechnie) : socle lesté et buse verticale."""
    box([-5, 0, -5], [5, 2, 5], "metal")
    box([-5.2, 2, -5.2], [5.2, 2.4, 5.2], "noir")
    cyl((0, 0), 2.2, 2.4, 9, "noir", haut="metal")
    cyl((0, 0), 1.2, 9, 11, "metal")
    box([-4.8, 2, 4.8], [-2, 3.5, 5.3], "rouge")                         # boîtier de commande


def m_canon_co2():
    """Canon à CO2 (jet blanc) : socle, flexible et buse orientable."""
    box([-5, 0, -5], [5, 1.5, 5], "metal")
    box([-1.5, 1.5, -1.5], [1.5, 6, 1.5], "noir")
    rot = (-22.5, "x", (0, 6, 0))
    box([-1.6, 5, -2], [1.6, 8, 6], "alu", rot=rot)
    box([-2, 4.6, 6], [2, 8.4, 7], "noir", rot=rot)


def m_flight_case():
    """Flight case 1 x 0,6 x 0,6 bloc, coins et cornières en aluminium."""
    box([-8, 0.5, -5], [8, 10, 5], "noir")
    for (x0, x1) in ((-8.3, -7.4), (7.4, 8.3)):
        box([x0, 0.3, -5.3], [x1, 10.3, 5.3], "alu")
    box([-8.3, 9.4, -5.3], [8.3, 10.3, 5.3], "alu", faces=("up", "north", "south"))
    box([-8.3, 0.3, -5.3], [8.3, 1.2, 5.3], "alu", faces=("down", "north", "south"))
    box([-2, 5, 5], [2, 6, 5.6], "metal")
    for x in (-6.5, 5.5):
        for z in (-4, 3):
            box([x, 0, z], [x + 1, 0.5, z + 1], "noir")


def m_pupitre_dj():
    """Régie DJ : table noire, platines et table de mixage, logo d'or sur la façade."""
    box([-16, 0, -6], [16, 14, 6], "noir", avant="noir")
    box([-6, 4, 6], [6, 10, 6.3], "or")
    box([-16.3, 14, -6.3], [16.3, 15, 6.3], "metal")
    for x in (-11, 7):
        box([x - 4, 15, -4], [x + 4, 16, 4], "noir")
        box([x - 3, 16, -3], [x + 3, 16.3, 3], "noir", faces=("up",), avant=None)
        box([x - 2.5, 16.3, -2.5], [x + 2.5, 16.5, 2.5], "woofer", faces=("up",))
    box([-3, 15, -4], [3, 16.5, 4], "noir")
    box([-2.5, 16.5, -3.5], [2.5, 16.7, 3.5], "leds", faces=("up",))


# ---------------------------------------------------------------- poutre (structure alu carrée)

D_POUTRE = 5.25      # demi-écart entre les membrures (poutre de 12 px, soit 0,75 bloc)
R_TUBE = 0.75        # demi-épaisseur des tubes


def _troncon_poutre(n_blocs):
    """Poutre horizontale qui part du bloc posé et s'éloigne du joueur (vers -z) sur n_blocs blocs."""
    z_av, z_ar = 8.0, 8.0 - 16 * n_blocs
    d, r, yc = D_POUTRE, R_TUBE, 8.0
    for sx in (-1, 1):                                                   # 4 membrures
        for sy in (-1, 1):
            box([sx * d - r, yc + sy * d - r, z_ar], [sx * d + r, yc + sy * d + r, z_av], "alu")
    L = 2 * d * math.sqrt(2) / 2                                         # demi-longueur d'une diagonale
    for b in range(n_blocs):
        zc = z_av - 16 * b - 8
        sens = 45 if b % 2 == 0 else -45
        for sx in (-1, 1):                                               # treillis des côtés (plan y-z)
            box([sx * d - 0.45, yc - L, zc - 0.45], [sx * d + 0.45, yc + L, zc + 0.45], "alu",
                rot=(sens, "x", (sx * d, yc, zc)))
        for sy in (-1, 1):                                               # treillis dessus/dessous (plan x-z)
            box([-L, yc + sy * d - 0.45, zc - 0.45], [L, yc + sy * d + 0.45, zc + 0.45], "alu",
                rot=(sens, "y", (0, yc + sy * d, zc)))
        for zz in (zc + 7.6, zc - 7.6):                                  # cadres d'extrémité de chaque bloc
            box([-d, yc - d - 0.4, zz - 0.4], [d, yc - d + 0.4, zz + 0.4], "alu")
            box([-d, yc + d - 0.4, zz - 0.4], [d, yc + d + 0.4, zz + 0.4], "alu")
            box([-d - 0.4, yc - d, zz - 0.4], [-d + 0.4, yc + d, zz + 0.4], "alu")
            box([d - 0.4, yc - d, zz - 0.4], [d + 0.4, yc + d, zz + 0.4], "alu")
    for zz in (z_av, z_ar):                                              # manchons de raccord
        for sx in (-1, 1):
            for sy in (-1, 1):
                box([sx * d - r - 0.3, yc + sy * d - r - 0.3, zz - 0.6 if zz == z_av else zz],
                    [sx * d + r + 0.3, yc + sy * d + r + 0.3, zz if zz == z_av else zz + 0.6], "metal")


def m_poutre_1():
    """Poutre alu, tronçon d'un bloc."""
    _troncon_poutre(1)


def m_poutre_4():
    """Poutre alu, tronçon de 4 blocs (part du bloc posé, vers l'avant)."""
    _troncon_poutre(4)


def m_poutre_8():
    """Poutre alu, tronçon de 8 blocs (part du bloc posé, vers l'avant)."""
    _troncon_poutre(8)


def m_poutre_verticale():
    """Pied de poutre vertical d'un bloc (se pose en colonne)."""
    n0 = len(EL)
    _troncon_poutre(1)
    for e in EL[n0:]:                                                    # z -> y : on redresse le tronçon
        for k in ("from", "to"):
            x, y, z = e[k]
            e[k] = [x, z, 16 - y]
        a, b = e["from"], e["to"]
        e["from"] = [min(a[i], b[i]) for i in range(3)]
        e["to"] = [max(a[i], b[i]) for i in range(3)]
        if "rotation" in e:
            r = e["rotation"]
            x, y, z = r["origin"]
            r["origin"] = [x, z, 16 - y]
            if r["axis"] == "y":
                r["axis"] = "z"
                r["angle"] = -r["angle"]
        f = e["faces"]
        e["faces"] = {"north": f.get("up"), "south": f.get("down"), "up": f.get("south"), "down": f.get("north"),
                      "east": f.get("east"), "west": f.get("west")}
        e["faces"] = {k: v for k, v in e["faces"].items() if v}


def m_poutre_angle():
    """Cube d'angle : jonction de poutres dans les 6 directions."""
    d, yc = D_POUTRE + 0.6, 8.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            box([sx * D_POUTRE - 1, yc + sy * D_POUTRE - 1, -d], [sx * D_POUTRE + 1, yc + sy * D_POUTRE + 1, d], "alu")
            box([-d, yc + sy * D_POUTRE - 1, sx * D_POUTRE - 1], [d, yc + sy * D_POUTRE + 1, sx * D_POUTRE + 1], "alu")
            box([sx * D_POUTRE - 1, yc - d, sy * D_POUTRE - 1], [sx * D_POUTRE + 1, yc + d, sy * D_POUTRE + 1], "alu")
    box([-3, yc - 3, -3], [3, yc + 3, 3], "metal")


# ---------------------------------------------------------------- projecteurs d'éclairage (optique séparée)
# Chaque projecteur a deux modèles : le corps, et son optique seule, posée au même endroit. WzEclairage
# rend l'optique lumineuse quand le projecteur est allumé.

ROT_PROJ = (-22.5, "x", (0, 7, 0))     # posé : vers le haut ; suspendu (retourné) : vers le bas


def _lyre_fixation(largeur, haut):
    box([-largeur, 0, -3], [largeur, 1, 3], "metal")
    box([-largeur - 0.6, 1, -0.6], [-largeur, haut, 0.6], "metal")
    box([largeur, 1, -0.6], [largeur + 0.6, haut, 0.6], "metal")


def m_wash():
    """Projecteur wash à lentille de Fresnel, avec ses volets (coupe-flux)."""
    _lyre_fixation(5.2, 9)
    box([-4.8, 2.5, -5], [4.8, 11.5, 4.5], "noir", rot=ROT_PROJ)
    box([-5.2, 2.2, 4.5], [5.2, 11.8, 5.2], "noir", rot=ROT_PROJ, faces=("north", "east", "west", "up", "down"))
    box([-4.6, 11.8, 5.0], [4.6, 12.1, 8.5], "metal", rot=ROT_PROJ)        # volets
    box([-4.6, 1.9, 5.0], [4.6, 2.2, 8.5], "metal", rot=ROT_PROJ)
    box([-5.5, 2.6, 5.0], [-5.2, 11.4, 8.5], "metal", rot=ROT_PROJ)
    box([5.2, 2.6, 5.0], [5.5, 11.4, 8.5], "metal", rot=ROT_PROJ)
    box([-2, 11.5, -3], [2, 12.5, 1], "metal", rot=ROT_PROJ)               # poignée


def m_wash_optique():
    box([-4.3, 2.9, 4.5], [4.3, 11.1, 5.0], "lampe", rot=ROT_PROJ, faces=("south",))


def m_decoupe():
    """Découpe : long fût, couteaux de cadrage sur le dessus et les côtés, lampe à l'arrière."""
    _lyre_fixation(3.8, 8.5)
    box([-3, 4, -9], [3, 10, 7], "noir", rot=ROT_PROJ)
    box([-2.4, 4.6, 7], [2.4, 9.4, 10.5], "noir", rot=ROT_PROJ)
    box([-3.6, 3.4, -12.5], [3.6, 10.6, -9], "noir", rot=ROT_PROJ, avant="grille")
    for (a, b) in (([-0.5, 10, -2], [0.5, 11.6, -1]), ([-0.5, 2.4, -2], [0.5, 4, -1]),
                   ([-4.6, 6.5, -2], [-3, 7.5, -1]), ([3, 6.5, -2], [4.6, 7.5, -1])):
        box(a, b, "metal", rot=ROT_PROJ)


def m_decoupe_optique():
    box([-2, 5, 10.5], [2, 9, 10.8], "lampe", rot=ROT_PROJ, faces=("south",))


def m_blinder():
    """Blinder 4 lampes, tourné vers le public."""
    box([-6, 0, -3], [6, 1, 3], "metal")
    box([-8.6, 1, -0.6], [-8, 7, 0.6], "metal")
    box([8, 1, -0.6], [8.6, 7, 0.6], "metal")
    box([-8, 2, -1.5], [8, 12.5, 1.5], "noir")
    for x in (-4, 4):
        for y in (4.6, 9.9):
            box([x - 2.4, y - 2.4, 1.5], [x + 2.4, y + 2.4, 2.5], "metal", faces=("north", "east", "west", "up", "down"))


def m_blinder_optique():
    for x in (-4, 4):
        for y in (4.6, 9.9):
            box([x - 2, y - 2, 1.5], [x + 2, y + 2, 2.0], "lampe", faces=("south",))


def m_poursuite():
    """Poursuite sur trépied : long corps orientable, poignées à l'arrière."""
    box([-0.7, 0, -0.7], [0.7, 15, 0.7], "metal")
    for (axe, ang, dx, dz) in (("x", 22.5, 0, 1), ("x", -22.5, 0, -1), ("z", 22.5, -1, 0)):
        box([-0.4 + dx * 2.2, 0, -0.4 + dz * 2.2], [0.4 + dx * 2.2, 9, 0.4 + dz * 2.2], "metal",
            rot=(ang, axe, (dx * 2.2, 9, dz * 2.2)))
    box([-1.5, 14, -1.5], [1.5, 15.5, 1.5], "noir")
    box([-3, 15.5, -12], [3, 21.5, 10], "noir")
    box([-2.6, 15.9, 10], [2.6, 21.1, 13.5], "noir")
    box([-3.4, 15.2, -6], [3.4, 15.6, 6], "metal")
    box([-4.5, 17, -12.5], [-3, 18, -8], "metal")
    box([3, 17, -12.5], [4.5, 18, -8], "metal")
    box([-1, 21.5, -2], [1, 23, 4], "noir")                                # viseur


def m_poursuite_optique():
    box([-2.2, 16.3, 13.5], [2.2, 20.7, 13.8], "lampe", faces=("south",))


# ---------------------------------------------------------------- néons et DJ booth (teintés par WzLumieres)

# lettres en néon : traits (x0, y0, x1, y1) sur une hauteur de capitale de 32, en pixels réels de la lettre.
# Les traits sont droits ou inclinés de 22,5° ou 45° (angles permis par les modèles Minecraft).
T22 = 32 * math.tan(math.radians(22.5))
LETTRES = {
    "i": [(0, 0, 0, 32)],
    "x": [(0, 0, T22, 32), (T22, 0, 0, 32)],
    "w": [(0, 32, 0, 0), (0, 0, 12, 12), (12, 12, 24, 0), (24, 0, 24, 32)],
    "o": [(5, 0, 15, 0), (15, 0, 20, 5), (20, 5, 20, 27), (20, 27, 15, 32), (15, 32, 5, 32), (5, 32, 0, 27),
          (0, 27, 0, 5), (0, 5, 5, 0)],
    "z": [(0, 32, 20, 32), (20, 32, 20 - T22, 0), (0, 0, 20, 0)],
    "r": [(0, 0, 0, 32), (0, 32, 12, 32), (12, 32, 16, 28), (16, 28, 16, 21), (16, 21, 12, 17), (12, 17, 0, 17),
          (9, 17, 9 + 17 * math.tan(math.radians(22.5)), 0)],
    "f": [(0, 0, 0, 32), (0, 32, 16, 32), (0, 17, 12, 17)],
}
LETTRES["o_circ"] = LETTRES["o"] + [(5, 35, 10, 40), (10, 40, 15, 35)]


def tube(x0, y0, x1, y1, e, z0, z1):
    """Tube de néon d'épaisseur e entre deux points du plan de la lettre (face avant vers +z)."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    a = math.degrees(math.atan2(dy, dx)) - 90
    while a > 90:
        a -= 180
    while a <= -90:
        a += 180
    a = round(a, 3)
    if abs(a) < 0.01:
        box([mx - e / 2, my - L / 2 - e / 2, z0], [mx + e / 2, my + L / 2 + e / 2, z1], "neon")
        return
    if abs(abs(a) - 90) < 0.01:
        box([mx - L / 2 - e / 2, my - e / 2, z0], [mx + L / 2 + e / 2, my + e / 2, z1], "neon")
        return
    assert min(abs(a - v) for v in (22.5, -22.5, 45, -45)) < 0.01, f"angle {a} impossible"
    box([mx - e / 2, my - L / 2, z0], [mx + e / 2, my + L / 2, z1], "neon", rot=(a, "z", (mx, my, (z0 + z1) / 2)))
    for (px, py) in ((x0, y0), (x1, y1)):                                     # raccords aux angles
        box([px - e / 2, py - e / 2, z0], [px + e / 2, py + e / 2, z1], "neon")


def lettre_neon(nom, hauteur_blocs):
    """Lettre en néon posée sur son bloc : centrée en x, posée sur y = 0, tubes vers l'avant, rails derrière."""
    k = hauteur_blocs * 16 / 32
    traits = LETTRES[nom]
    xs = [v for t in traits for v in (t[0], t[2])]
    cx = (min(xs) + max(xs)) / 2
    e = 3.3 * max(1, k / 1.6)                                                # épaisseur du tube
    for (x0, y0, x1, y1) in traits:
        tube((x0 - cx) * k, y0 * k + e, (x1 - cx) * k, y1 * k + e, e, 0, e)
    larg = (max(xs) - min(xs)) * k + e
    for yy in (0.25, 0.75):                                                    # rails de fixation, noirs
        y = 32 * k * yy + e
        box([-larg / 2, y - 0.6, -1.6], [larg / 2, y + 0.6, -0.4], "noir")
    box([-0.8, 0, -1.6], [0.8, 32 * k * 0.75 + e, -0.4], "noir")              # potelet


def _moniteur(x, y, z, l=12, h=8):
    """Écran sur pied, tourné vers l'opérateur (-z)."""
    box([x - 2.5, y, z - 1.5], [x + 2.5, y + 0.5, z + 1.5], "metal")
    box([x - 0.6, y + 0.5, z - 0.4], [x + 0.6, y + 3, z + 0.4], "metal")
    box([x - l / 2, y + 2.4, z - 0.9], [x + l / 2, y + 2.4 + h, z - 0.1], "noir")
    box([x - l / 2 + 0.5, y + 2.9, z - 1], [x + l / 2 - 0.5, y + 1.9 + h, z - 0.9], "ecran", faces=("north",))


def _lampe_col(x, y, z):
    """Petite lampe de console à col de cygne."""
    box([x - 0.25, y, z - 0.25], [x + 0.25, y + 5, z + 0.25], "metal")
    box([x - 0.25, y + 4.6, z - 3], [x + 0.25, y + 5, z], "metal")
    box([x - 0.6, y + 4, z - 3.6], [x + 0.6, y + 4.8, z - 2.4], "or")


def m_table_regie():
    """Table de régie de 3 blocs : milieu libre pour le pupitre de WzRegie (plateau à 15,5 px), un écran de chaque côté."""
    box([-24, 14.5, -8], [24, 15.5, 7], "metal")
    box([-24, 0, 6], [24, 14.5, 6.6], "noir")                                    # panneau côté scène
    for x in (-23.6, 22.4):
        box([x, 0, -7], [x + 1.2, 14.5, 6], "alu")
    box([-22, 3, 2], [22, 3.6, 6], "metal")                                    # tablette et boîtiers
    for x in (-16, 0, 16):
        box([x - 5, 3.6, 2.4], [x + 5, 6.6, 5.8], "noir")
        box([x - 4.4, 4.2, 2.3], [x + 4.4, 5.4, 2.4], "leds", faces=("north",))
    for x in (-16.8, 16.8):
        _moniteur(x, 15.5, 3, 12, 8)
        box([x - 5, 15.5, -5], [x + 5, 16, -2], "noir")                        # clavier
    box([-10.4, 15.5, -4.4], [-9.4, 15.9, -2.8], "metal")                        # souris
    box([9.6, 15.5, -4.4], [10.6, 15.9, -2.8], "metal")


def _console(meuble=12):
    """Meuble et plan incliné d'une console de 2 blocs, relevé vers la scène."""
    box([-14, 0, -4], [14, 1, 6], "metal")
    box([-13, 1, -3], [13, meuble, 5.4], "noir")
    for x in (-15.6, 14.6):
        box([x, meuble - 2, -7], [x + 1, meuble + 5.4, 6.4], "alu")
    box([-14.6, meuble, -6.6], [14.6, meuble + 1.6, 6], "noir")
    return meuble + 1.6


def m_console_lumiere():
    """Console lumière : deux écrans tactiles, touches lumineuses, une rangée de faders, lampe."""
    y = _console()
    rot = (-22.5, "x", (0, y, -6.6))
    box([-14.4, y, -6.6], [14.4, y + 0.8, 6.4], "metal", rot=rot)
    for i in range(10):                                                        # faders
        x = -12.6 + i * 2.8
        box([x - 0.15, y + 0.8, -5.8], [x + 0.15, y + 0.9, -2.2], "noir", rot=rot)
        h = -5.2 + (i * 7 % 5) * 0.6
        box([x - 0.6, y + 0.8, h], [x + 0.6, y + 1.6, h + 0.7], "rouge" if i == 9 else "alu", rot=rot)
    box([-13, y + 0.8, -1.6], [13, y + 1.1, 0.4], "leds", faces=("up",), rot=rot)
    for x0, x1 in ((-13.4, -0.6), (0.6, 13.4)):
        box([x0, y + 0.8, 1], [x1, y + 1.2, 6], "ecran", faces=("up", "north"), rot=rot)
    _lampe_col(13.6, y + 5, 5.6)


def m_console_son():
    """Console son : trois rangées de potards, longue rangée de faders et bandeau de vumètres."""
    y = _console()
    rot = (-22.5, "x", (0, y, -6.6))
    box([-14.4, y, -6.6], [14.4, y + 0.8, 6.4], "noir", rot=rot)
    for i in range(14):
        x = -13 + i * 2
        h = -5.4 + (i * 5 % 7) * 0.45
        box([x - 0.45, y + 0.8, h], [x + 0.45, y + 1.5, h + 0.6], "or" if i == 13 else "alu", rot=rot)
        for z in (-1.2, 0.4, 2.0):
            box([x - 0.4, y + 0.8, z], [x + 0.4, y + 1.4, z + 0.8], "rouge" if (i + int(z * 5)) % 5 == 0 else "metal", rot=rot)
    box([-13.6, y + 0.8, 3.6], [13.6, y + 2.2, 6.2], "noir", rot=rot)
    box([-13, y + 1, 3.5], [13, y + 2, 3.6], "leds", faces=("north",), rot=rot)
    _lampe_col(-13.6, y + 5, 5.6)


def m_dj_booth():
    """DJ booth : meuble de 7 blocs de large, platines et table de mixage dessus (façade LED séparée)."""
    L, H, P = 56, 13, 14                       # demi-largeur, hauteur, demi-profondeur
    box([-L, 0, -P], [L, H, P], "noir")
    box([-L - 0.4, H, -P - 0.4], [L + 0.4, H + 1, P + 0.4], "metal")          # plateau
    box([-L - 0.4, 0, -P - 0.4], [L + 0.4, 1, P + 0.4], "metal")              # plinthe
    for x in (-L, L):                                                          # montants alu des côtés
        box([x - 0.6, 0, P - 0.6], [x + 0.6, H, P + 0.6], "alu")
    # le DJ se tient derrière (-z) : molettes de son côté, écrans tournés vers lui
    for x in (-19, 19):                                                        # platines CDJ
        box([x - 7, H + 1, -9], [x + 7, H + 3, 9], "noir")
        box([x - 5, H + 3, -8], [x + 5, H + 3.3, 2], "woofer", faces=("up",))
        box([x - 6, H + 3, 4], [x + 6, H + 4, 8], "noir")
        box([x - 5.5, H + 3.5, 4.5], [x + 5.5, H + 4.1, 7.5], "ecran", faces=("north", "up"))
    box([-8, H + 1, -9], [8, H + 4, 9], "noir")                                # table de mixage
    box([-7, H + 4, -8], [7, H + 4.2, 8], "leds", faces=("up",))
    box([28, H + 1, -2], [44, H + 1.6, 10], "alu")                             # ordinateur, écran vers le DJ
    box([28, H + 1.6, 10], [44, H + 11.6, 10.8], "noir", avant=None, rot=(22.5, "x", (36, H + 1.6, 10.4)))
    box([28.6, H + 2.2, 9.9], [43.4, H + 11, 10], "ecran", faces=("north",), rot=(22.5, "x", (36, H + 1.6, 10.4)))


def _jupe(n):
    """Jupe de scène de 3 blocs de haut sur n blocs, au bord avant du bloc posé, vers la droite (vue du public)."""
    for i in range(n):
        x0 = -8 + 16 * i
        for j in range(3):                                                     # un panneau de tissu par bloc
            box([x0, 16 * j, 6.6], [x0 + 16, 16 * (j + 1), 7.4], "tissu")
    box([-8, 46.6, 6.2], [-8 + 16 * n, 48, 7.8], "metal")                     # rail d'accroche sous le plateau


def _jupe_angle(cote):
    """Angle de jupe : bord avant et bord de côté du même bloc (cote = -1 gauche, +1 droite, vu du public)."""
    _jupe(1)
    x = 7.0 * cote
    for j in range(3):
        box([x - 0.4, 16 * j, -8], [x + 0.4, 16 * (j + 1), 7.4], "tissu")
    box([x - 0.8, 46.6, -8], [x + 0.8, 48, 7.8], "metal")


def m_jupe_angle_g():
    _jupe_angle(-1)


def m_jupe_angle_d():
    _jupe_angle(1)


def m_jupe_1():
    _jupe(1)


def m_jupe_4():
    _jupe(4)


def m_baton_lumineux():
    """Bâton lumineux du public (porté au-dessus de la tête par WzPublic, teinté et allumé par le plugin)."""
    box([-1.2, 0, -1.2], [1.2, 3, 1.2], "noir")                               # poignée
    box([-1, 3, -1], [1, 12, 1], "neon")                                       # tube lumineux


def m_pied_micro():
    """Pied de micro de scène : embase ronde, perche, micro incliné vers l'orateur."""
    box([-4, 0, -4], [4, 0.8, 4], "noir")
    box([-0.5, 0.8, -0.5], [0.5, 22, 0.5], "metal")
    box([-0.4, 21.5, -0.4], [0.4, 22.3, 6], "metal", rot=(22.5, "x", (0, 22, 0)))
    box([-1, 22, 5.5], [1, 23.6, 9], "grille", rot=(22.5, "x", (0, 22, 0)))


def m_pupitre():
    """Pupitre d'orateur noir, plateau incliné vers l'orateur, liseré doré."""
    box([-7, 0, -5], [7, 1, 5], "noir")
    box([-5, 1, -3.5], [5, 17, 3.5], "noir")
    box([-5.2, 9, 3.4], [5.2, 10, 3.7], "or")
    box([-7, 17, -5], [7, 18, 5], "noir", rot=(-22.5, "x", (0, 17, 0)))


def m_dj_booth_facade():
    """Façade LED du DJ booth (teintée et allumée par WzLumieres)."""
    box([-54, 1.5, 14], [54, 12, 14.4], "panneau_led", faces=("south",))


# ============================================================== tranchée

def _sac(x, y, z, l=10.2, h=5.6, p=8.0, ton=1, noeud=0, le_long="x"):
    """Un sac couché, centré en (x, z), posé en y : un corps ventru et une bande plus large, plus basse, qui l'arrondit."""
    tex = f"sac{ton}"
    d = (l / 2, p / 2) if le_long == "x" else (p / 2, l / 2)
    a = 1.15
    box([x - d[0] + a, y, z - d[1] + a], [x + d[0] - a, y + h, z + d[1] - a], tex)
    box([x - d[0], y + .9, z - d[1]], [x + d[0], y + h - 1.1, z + d[1]], tex)
    if noeud:                                                            # col noué
        e = d[0] if le_long == "x" else d[1]
        c = (x + noeud * (e + .5), z) if le_long == "x" else (x, z + noeud * (e + .5))
        box([c[0] - .8, y + 1.5, c[1] - 1.1], [c[0] + .8, y + 3.6, c[1] + 1.1], "cuir")


def _rang(x0, x1, y, z, decale, rng, p=8.0, h=5.6, trous=0.0):
    """Un rang de sacs bout à bout entre x0 et x1 ; décalé d'un demi-sac un rang sur deux."""
    n = max(1, round((x1 - x0) / 10))
    pas = (x1 - x0) / n
    bords = [x0 + pas * i for i in range(n + 1)] if not decale else [x0] + [x0 + pas * (i + .5) for i in range(n)] + [x1]
    for a, b in zip(bords, bords[1:]):
        if trous and rng.random() < trous:
            continue
        _sac((a + b) / 2, y + rng.uniform(-.15, .15), z + rng.uniform(-.45, .45), b - a + .3, h + rng.uniform(-.2, .3), p, int(rng.integers(1, 4)))


def _mur_sacs(blocs, graine):
    rng = np.random.default_rng(graine)
    x0, x1 = -8, -8 + 16 * blocs
    for k in range(3):
        _rang(x0, x1, k * 5.3, 3.9, k % 2, rng)
    _rang(x0, x1, 10.6, -3.9, 0, rng)                                    # l'arrière ne se voit qu'au sommet
    box([x0 + 1, 0, -7], [x1 - 1, 10.8, 1], "sac3")


def m_sacs_1():
    """Muret de sacs, 1 bloc de haut."""
    _mur_sacs(1, 4)


def m_sacs_3():
    _mur_sacs(3, 9)


def _crete(graine):
    rng = np.random.default_rng(graine)
    _rang(-8, 40, 0, 3.6, 0, rng)
    _rang(-8, 40, 0, -4.2, 1, rng)
    _rang(-6, 38, 5.3, 1.2, 0, rng, trous=.28)
    _sac(9, 10.6, .5, 10, 5.2, 7.6, 2, noeud=1)


def m_sacs_crete_3():
    """Crête de parapet, irrégulière, 3 blocs de long."""
    _crete(12)


def m_sacs_rang_3():
    """Un seul rang de sacs, 3 blocs de long, pour un linteau ou un rebord."""
    rng = np.random.default_rng(21)
    _rang(-8, 40, 0, 3.7, 0, rng)
    _rang(-8, 40, 0, -4.1, 1, rng)


def m_sacs_tas():
    """Tas de sacs jetés en vrac, environ 2 blocs de large."""
    for x, y, z, ton, sens, nd in ((-6.5, 0, 4, 1, "x", -1), (4.5, 0, 5, 2, "x", 0), (13.5, 0, 1, 3, "z", 1), (-9, 0, -5, 3, "z", 0), (0, 0, -4, 1, "x", 0), (6.5, 0, -8, 2, "z", 0),
                                   (-2, 5.4, 2.5, 3, "x", 0), (5.2, 5.4, -2, 1, "z", -1), (-6, 5.4, -4, 2, "z", 0), (0, 10.8, -.5, 1, "x", 1)):
        _sac(x, y, z, 10.4, 5.6, 8, ton, nd, sens)


def m_radio():
    """Radio de campagne : coffre kaki, haut-parleur toilé, cadran éclairé, antenne dépliée et combiné."""
    box([-7, .8, -3.6], [7, 10.4, 3.2], "kaki", avant="radio_face")
    for x in (-6.4, 4.6):                                                # patins et coins renforcés
        box([x, 0, -3], [x + 1.8, .8, 2.8], "noir")
    for x in (-7.25, 6.55):
        box([x, .6, -3.8], [x + .7, 10.6, -2.9], "metal")
        box([x, .6, 2.65], [x + .7, 10.6, 3.45], "metal")
    c = box([1.5, 6.4, 3.1], [5.9, 9.5, 3.5], "noir", avant="cadran")    # cadran, lumineux
    c["light_emission"] = 15
    box([1.2, 6.1, 2.9], [6.2, 9.8, 3.25], "metal")
    for x, r in ((2.4, .75), (3.75, .55), (5.1, .75)):                   # boutons
        box([x - r, 3.4 - r, 3.1], [x + r, 3.4 + r, 4.1], "noir")
        box([x - r, 3.4 - r, 3.1], [x + r, 3.4 + r, 4.05], "noir", rot=(45, "z", (x, 3.4, 3.6)))
        box([x - .12, 3.4, 4.05], [x + .12, 3.4 + r, 4.25], "alu")
    for x in (-4.6, 3.9):                                                # poignée de cuir
        box([x, 10.4, -.7], [x + .7, 12, .3], "metal")
    box([-4.8, 11.7, -.9], [4.8, 12.4, .5], "cuir")
    box([6.2, 10.2, -2.6], [7, 11.4, -1.8], "metal")                     # antenne
    box([6.4, 11.2, -2.4], [6.8, 20, -2], "alu", rot=(-22.5, "z", (6.6, 11.2, -2.2)))
    box([6.47, 20, -2.33], [6.73, 29, -2.07], "alu", rot=(-22.5, "z", (6.6, 11.2, -2.2)))
    box([6.3, 28.8, -2.5], [6.9, 29.5, -1.9], "noir", rot=(-22.5, "z", (6.6, 11.2, -2.2)))
    box([-8.6, 2.2, -1.2], [-7.2, 8.6, .4], "noir")                      # combiné accroché sur le côté
    for y in (1.8, 7.2):
        box([-9.3, y, -1.6], [-7.2, y + 2, .8], "noir")
    box([-8.3, .3, -.7], [-7.9, 2, -.3], "noir"); box([-8.3, .2, -.7], [-6.8, .6, -.3], "noir")


# ============================================================== cryogénie

def _disque(rayon, z0, z1, tex, cy=8):
    """Disque face à +z, approché par huit bandes ; chacune est un cheveu moins épaisse que la précédente (pas de scintillement)."""
    d = rayon * .199
    for i, (a, b, angle) in enumerate(((rayon, d, 0), (d, rayon, 0), (rayon, d, 22.5), (d, rayon, 22.5), (rayon, d, 45), (d, rayon, 45), (rayon, d, -22.5), (d, rayon, -22.5))):
        e = .025 * i
        box([-a, cy - b, z0 + e], [a, cy + b, z1 - e], tex, rot=(angle, "z", (0, cy, 0)) if angle else None)


def m_engrenage_gele():
    """L'engrenage de l'Empire pris dans la glace, 5 blocs de diamètre."""
    R = 31
    _disque(R, -3, 3, "gel_brun")
    for i, (a, angle) in enumerate(((0, 0), (1, 0), (0, 45), (1, 45))):    # huit dents
        w, h = (R + 9, 6.2) if a else (6.2, R + 9)
        box([-w, 8 - h, -2.6 + .03 * i], [w, 8 + h, 2.6 - .03 * i], "gel_brun", rot=(angle, "z", (0, 8, 0)) if angle else None)
    _disque(19, -4, 4, "gel_orange")
    _disque(9, -5, 5, "gel_brun")
    for e in EL:                                                        # même grain partout : la texture couvre l'engrenage entier
        for k in ("north", "south"):
            (x0, y0, _), (x1, y1, _) = e["from"], e["to"]
            u = lambda v: round((v + 42) / 84 * 16, 3)
            e["faces"][k]["uv"] = [u(x0), u(8 - y1), u(x1), u(8 - y0)]
    for x0, x1, y in ((-6.6, 6.6, 47.6), (-26, -17, 33.6), (17, 26, 33.6)):  # neige accrochée au-dessus
        box([x0, y, -2.8], [x1, y + 1.6, 2.8], "neige")
    for x, l in ((-15, 9), (-9, 6), (-3, 12), (4, 7), (11, 10)):          # glaçons sous le moyeu
        y = 8 - (R ** 2 - x ** 2) ** .5
        box([x - 1, y - l, -.8], [x + 1, y + 1, 1.2], "glacon")


def _glacon(x, z, l, r):
    for k, (a, b) in enumerate(((1, .42), (.68, .74), (.36, 1))):
        box([x - r * a, 16 - l * b, z - r * a], [x + r * a, 16 - (0 if k == 0 else l * (.40 if k == 1 else .72)), z + r * a], "glacon")


def m_glacons():
    """Bouquet de glaçons pendant du plafond."""
    for x, z, l, r in ((-4.5, 3, 20, 2.1), (1, -2, 30, 2.6), (5.6, 2.6, 14, 1.7), (-2, -5.6, 11, 1.4), (5, -5, 18, 1.8), (.6, 5.6, 9, 1.2), (-6.4, -2.4, 13, 1.5)):
        _glacon(x, z, l, r)


# ============================================================== couronnement

def m_trone():
    """Trône consulaire : chêne sombre, velours rouge, l'engrenage au sommet du dossier ; l'or se limite aux filets."""
    b, v, o = "bois_noble", "velours", "or"
    box([-10, 0, -8], [10, 1.6, 9], b); box([-10.2, 1.6, -8.2], [10.2, 2.1, 9.2], o)            # socle
    box([-9.4, 2.1, -7.4], [9.4, 2.4, 8.4], v)
    for x in (-8.6, 8.6):
        box([x - 1.3, 2.1, 5.4], [x + 1.3, 13.2, 8], b); box([x - 1.6, 6.6, 5.1], [x + 1.6, 7.4, 8.3], o)      # pieds avant
        box([x - 1.3, 2.1, -7.4], [x + 1.3, 25.4, -4.6], b)                                             # montants
        box([x - 1.7, 25.4, -7.8], [x + 1.7, 26.4, -4.2], o); box([x - 1.1, 26.4, -7.1], [x + 1.1, 28.4, -4.9], b)
        box([x - .9, 26.9, -6.9], [x + .9, 28.0, -5.1], b, rot=(45, "y", (x, 27, -6)))
        box([x - 1.5, 13.2, -5], [x + 1.5, 14.4, 8.8], b); box([x - 1.1, 14.4, -4], [x + 1.1, 15.1, 6.4], v)     # accoudoirs
        box([x - 1.9, 12.6, 7.4], [x + 1.9, 15, 9.4], o)
        box([x - .7, 9.6, -4.6], [x + .7, 10.4, 5.4], b)
        for z in (-2.6, .4, 3.4):
            box([x - .5, 10.4, z - .5], [x + .5, 13.2, z + .5], b)
    box([-7.4, 4.8, -6], [7.4, 7.2, 7.6], b); box([-7.3, 5.6, 7.6], [7.3, 6.3, 7.9], o)                    # ceinture
    box([-7.3, 7.2, -4.8], [7.3, 9.4, 7.8], v)                                                         # assise
    box([-7.4, 7.2, -6.8], [7.4, 24, -5.4], b); box([-6.4, 9.4, -5.4], [6.4, 22.6, -4.5], v)                 # dossier
    for x in (-6.6, 6.6):
        box([x - .3, 9.4, -5.4], [x + .3, 22.9, -4.3], o)
    box([-6.9, 22.6, -5.4], [6.9, 23.2, -4.3], o)
    box([-7.4, 24, -7], [7.4, 25.6, -5], b); box([-5.6, 25.6, -6.9], [5.6, 27, -5.1], b)                   # fronton
    _disque(3.4, -6.6, -4.6, b, cy=28.6)
    for i, a in enumerate((0, 22.5, 45, -22.5)):
        for w, h in ((4.5, .75), (.75, 4.5)):
            box([-w, 28.6 - h, -6.3 + .02 * i], [w, 28.6 + h, -4.9 - .02 * i], o, rot=(a, "z", (0, 28.6, 0)) if a else None)
    for i, a in enumerate((0, 22.5, 45, -22.5)):                                                      # les dents de l'engrenage
        if i % 2 == 0:
            for w, h in ((5.7, .8), (.8, 5.7)):
                box([-w, 28.6 - h, -6.2 + .02 * i], [w, 28.6 + h, -5.0 - .02 * i], o, rot=(a, "z", (0, 28.6, 0)) if a else None)
    _disque(1.5, -6.9, -4.2, o, cy=28.6)


# ============================================================== catalogue

# nom : (fonction, libellé, suspendu ?, conseil de pose)
CATALOGUE = {
    "line_array": (m_line_array, "Line array (grappe de 16 modules)", True,
                   "barrière SOUS la poutre : la grappe pend d'environ 13 blocs (2 de large)"),
    "caisson_basses": (m_caisson, "Caisson de basses", False, "au sol, face au public"),
    "retour_scene": (m_retour, "Retour de scène", False, "au sol, en regardant l'artiste"),
    "lyre_socle": (m_lyre_socle, "Lyre asservie", False, "au sol ou sur la poutre, face au public"),
    "par_led": (m_par, "Projecteur PAR LED", False, "au sol ou sur la poutre"),
    "barre_led": (m_barre_led, "Barre LED", False, "au sol ou sur la poutre"),
    "laser": (m_laser, "Laser de scène", False, "au sol en fond de scène ou sur un praticable, face au public"),
    "machine_fumee": (m_fumee, "Machine à fumée", False, "au sol, buse vers le public"),
    "lance_flammes": (m_lance_flammes, "Lance-flammes de scène", False, "au sol, en bord de scène"),
    "canon_co2": (m_canon_co2, "Canon à CO2", False, "au sol, buse vers le public"),
    "flight_case": (m_flight_case, "Flight case", False, "au sol"),
    "regie_dj": (m_pupitre_dj, "Régie DJ", False, "au sol, face au public (2 blocs de large)"),
    "poutre_1": (m_poutre_1, "Poutre alu (1 bloc)", False, "dans l'axe de la poutre : elle s'aligne sur ton regard"),
    "poutre_4": (m_poutre_4, "Poutre alu (4 blocs)", False, "au départ du tronçon : elle part vers l'avant sur 4 blocs"),
    "poutre_8": (m_poutre_8, "Poutre alu (8 blocs)", False, "au départ du tronçon : elle part vers l'avant sur 8 blocs"),
    "poutre_verticale": (m_poutre_verticale, "Pied de poutre (1 bloc vertical)", False, "en colonne, un par bloc"),
    "poutre_angle": (m_poutre_angle, "Cube d'angle de poutre", False, "aux jonctions et aux coins"),
    "wash": (m_wash, "Projecteur wash (Fresnel)", False, "au sol ou sur la poutre, face à ce qu'il éclaire"),
    "decoupe": (m_decoupe, "Découpe", False, "au sol ou sur la poutre, face à ce qu'elle éclaire"),
    "blinder": (m_blinder, "Blinder 4 lampes", False, "face au public, au sol ou sur la poutre"),
    "poursuite": (m_poursuite, "Poursuite sur trépied", False, "au sol (régie ou tour), face à la scène"),
    "jupe_1": (m_jupe_1, "Jupe de scène (1 bloc)", False,
               "au sol, sous le bord de la scène, en regardant la scène depuis le public : 3 blocs de haut"),
    "jupe_4": (m_jupe_4, "Jupe de scène (4 blocs)", False,
               "au sol sous le bord de la scène, sur le bloc le plus à gauche vu du public : elle couvre 4 blocs vers la droite"),
    "jupe_angle_g": (m_jupe_angle_g, "Jupe de scène, angle gauche", False,
                     "au coin avant gauche de la scène (vu du public), même pose que les autres jupes"),
    "jupe_angle_d": (m_jupe_angle_d, "Jupe de scène, angle droit", False,
                     "au coin avant droit de la scène (vu du public), même pose que les autres jupes"),
    "table_regie": (m_table_regie, "Table de régie (3 blocs)", False,
                    "au sol, l'opérateur derrière, face à la scène ; le pupitre de /regie installer se pose au milieu"),
    "console_lumiere": (m_console_lumiere, "Console lumière (2 blocs)", False, "au sol, l'opérateur derrière, face à la scène"),
    "console_son": (m_console_son, "Console son (2 blocs)", False, "au sol, l'opérateur derrière, face à la scène"),
    "pied_micro": (m_pied_micro, "Pied de micro de scène", False, "au sol, l'orateur se place derrière, face au public"),
    "pupitre": (m_pupitre, "Pupitre d'orateur", False, "au sol, l'orateur se place derrière, face au public"),
    "dj_booth": (m_dj_booth, "DJ booth (7 blocs, façade LED)", False, "au centre de l'estrade, face au public : il s'étend sur 3 blocs de chaque côté"),
    "radio_campagne": (m_radio, "Radio de campagne", False, "sur une caisse ou une table, face aux visiteurs ; l'enceinte se crée sur le bloc du dessous"),
    "sacs_1": (m_sacs_1, "Muret de sacs de sable (1 bloc)", False, "au sol, face aux visiteurs"),
    "sacs_3": (m_sacs_3, "Muret de sacs de sable (3 blocs)", False, "au sol, sur le bloc le plus à gauche vu de face : il couvre 3 blocs vers la droite"),
    "sacs_crete_3": (m_sacs_crete_3, "Crête de sacs de sable (3 blocs)", False, "en haut d'un parapet, même pose que le muret de 3 blocs"),
    "sacs_rang_3": (m_sacs_rang_3, "Rang de sacs de sable (3 blocs)", False, "sur un rebord, même pose que le muret de 3 blocs"),
    "sacs_tas": (m_sacs_tas, "Tas de sacs de sable", False, "au sol, au milieu d'un espace de 2 blocs"),
    "engrenage_gele": (m_engrenage_gele, "Engrenage de l'Empire, gelé (5 blocs)", False, "au centre de l'emplacement, face aux visiteurs"),
    "trone": (m_trone, "Trône consulaire", False, "au sol ou sur l'estrade, face à l'assemblée"),
    "glacons": (m_glacons, "Glaçons", True, "barrière SOUS le plafond"),
}
NEONS = {   # nom : (lettre, hauteur en blocs, libellé)
    "neon_w": ("w", 2.5, "Néon W"), "neon_o": ("o", 2.5, "Néon O"), "neon_o_circ": ("o_circ", 2.5, "Néon Ô"),
    "neon_z": ("z", 2.5, "Néon Z"), "neon_r": ("r", 2.5, "Néon R"), "neon_f": ("f", 2.5, "Néon F"),
    "neon_grand_i": ("i", 6, "Néon I géant (IX)"), "neon_grand_x": ("x", 6, "Néon X géant (IX)"),
}
# boîtes données par /function wz_scene:objets : clé, titre, couleur, débuts des noms (la première qui convient l'emporte)
RANGEMENT = [
    ("lumieres", "Lyres, PAR, LED, lasers", "light_blue", ("lyre", "par_", "barre_led", "laser")),
    ("eclairage", "Éclairage", "yellow", ("wash", "decoupe", "blinder", "poursuite")),
    ("pyro", "Pyro et fumée", "orange", ("machine_fumee", "lance_flammes", "canon_co2")),
    ("son", "Son et DJ", "gray", ("line_array", "caisson", "retour", "regie_dj", "dj_booth", "table_regie", "console_", "pied_micro", "pupitre")),
    ("structure", "Poutres, jupes, caisses", "white", ("poutre", "jupe", "flight_case")),
    ("neons", "Néons", "magenta", ("neon",)),
    ("tranchee", "Tranchée", "brown", ("radio_", "sacs_")),
    ("glace", "Glace", "cyan", ("engrenage_gele", "glacons")),
    ("couronnement", "Couronnement", "red", ("trone",)),
]
# modèles annexes (posés automatiquement avec leur objet)
ANNEXES = {"baton_lumineux": m_baton_lumineux, "lyre_tete": m_lyre_tete, "dj_booth_facade": m_dj_booth_facade, "optique_wash": m_wash_optique, "optique_decoupe": m_decoupe_optique,
           "optique_blinder": m_blinder_optique, "optique_poursuite": m_poursuite_optique}
OPTIQUES = {"wash": "optique_wash", "decoupe": "optique_decoupe", "blinder": "optique_blinder",
            "poursuite": "optique_poursuite"}
SUSPENDUES = {"lyre_socle": "lyre_suspendue", "par_led": "par_suspendu"}  # variantes retournées


def construire(fn):
    EL.clear()
    fn()
    return [e for e in EL]


_NORMALE = {"up": (0, 1, 0), "down": (0, -1, 0), "north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0)}


def sans_faces_cachees(elements):
    """Retire les faces entièrement prises dans une autre pièce : invisibles, mais dessinées à chaque image par le jeu.
    Une face est cachée si ses 4 coins, juste devant elle, sont dans une même boîte droite (toutes les textures sont opaques)."""
    from render_mc import _rot, face_corners
    droites = [(i, np.array(e["from"]), np.array(e["to"])) for i, e in enumerate(elements) if "rotation" not in e and len(e["faces"]) == 6]
    out = []
    for i, e in enumerate(elements):
        faces = {}
        for k, fd in e["faces"].items():
            c = np.array(face_corners(e["from"], e["to"], k), float)
            c = np.vstack([c, c[1] + c[2] - c[0]]) + 1e-3 * np.array(_NORMALE[k])
            c = _rot(c, e.get("rotation"))
            # boîte ouverte : on peut voir l'intérieur, on n'y touche pas
            if len(e["faces"]) < 6 or not any(j != i and (c >= lo - 1e-6).all() and (c <= hi + 1e-6).all() for j, lo, hi in droites):
                faces[k] = fd
        if faces:
            out.append({**e, "faces": faces})
    return out


def emprise(elements):
    """(rayon horizontal, dessus, dessous) en blocs autour de l'entité, pour que le jeu sache quand l'objet est hors champ."""
    from render_mc import _rot
    pts = []
    for e in elements:
        f, t = e["from"], e["to"]
        pts.append(_rot(np.array([[x, y, z] for x in (f[0], t[0]) for y in (f[1], t[1]) for z in (f[2], t[2])], float), e.get("rotation")))
    p = np.vstack(pts)
    return float(np.hypot(p[:, 0], p[:, 2]).max()) / 16, float(p[:, 1].max() - 8) / 16, float(p[:, 1].min() - 8) / 16


def exporter(elements, nom):
    """Ramène les pixels réels dans -16..32 et écrit le modèle et sa définition d'objet."""
    pts = []
    for e in elements:
        pts += [e["from"], e["to"]]
    pts = np.array(pts)
    lo, hi = pts.min(0), pts.max(0)
    besoin = max(np.max(np.abs(lo[[0, 2]])), np.max(np.abs(hi[[0, 2]])), abs(lo[1] - 8), abs(hi[1] - 8)) / 23.9
    f_total = max(1, int(math.ceil(besoin * 4)) / 4)
    s = min(4.0, f_total) if f_total > 1 else 1
    k = round(f_total / s, 4)  # au-delà de 4 (limite de l'affichage), le reste passe par l'entité
    s = f_total / k

    F = s * k

    def conv(p):
        return [round(8 + p[0] / F, 4), round(8 + (p[1] - 8) / F, 4), round(8 + p[2] / F, 4)]

    els = []
    for e in elements:
        e = json.loads(json.dumps(e))
        e["from"], e["to"] = conv(e["from"]), conv(e["to"])
        if "rotation" in e:
            e["rotation"]["origin"] = conv(e["rotation"]["origin"])
        els.append(e)

    plo = np.array([conv(lo)]).ravel()
    phi = np.array([conv(hi)]).ravel()
    ext = float(max(phi - plo))
    centre = (plo + phi) / 2
    g = round(0.625 * 16 / max(ext, 16), 4)

    def vue(rotation, k):
        sc = round(g * k, 4)
        return {"rotation": rotation, "scale": [sc, sc, sc],
                "translation": [round(-(centre[i] - 8) * sc, 3) for i in range(3)]}

    textures = {k: f"{NS}:item/scene/{k}" for k in TEXTURES}
    textures["particle"] = f"{NS}:item/scene/noir"
    modele = {
        "credit": "Empire Consulaire de Wozorfoz",
        "textures": textures,
        "elements": els,
        "display": {
            "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [round(s, 4)] * 3},
            "gui": vue([30, 225, 0], 1.0),
            "ground": vue([0, 0, 0], 0.5),
            "thirdperson_righthand": vue([75, 45, 0], 0.6),
            "thirdperson_lefthand": vue([75, 45, 0], 0.6),
            "firstperson_righthand": vue([0, 45, 0], 0.6),
            "firstperson_lefthand": vue([0, 225, 0], 0.6),
        },
    }
    os.makedirs(f"{ASSETS}/models/item/scene", exist_ok=True)
    with open(f"{ASSETS}/models/item/scene/{nom}.json", "w", encoding="utf-8") as fh:
        json.dump(modele, fh, separators=(",", ":"))
    with open(f"{ASSETS}/items/{nom}.json", "w", encoding="utf-8") as fh:
        defn = {"type": "minecraft:model", "model": f"{NS}:item/scene/{nom}"}
        if any(f.get("tintindex") == 0 for e in elements for f in e["faces"].values()):
            defn["tints"] = [{"type": "minecraft:dye", "default": 0x3A3A40}]   # éteint : tube gris foncé
        json.dump({"model": defn}, fh, indent=1)
    return modele, s, k


# ============================================================== datapack

ROT = [("-45..45", 0), ("45..135", 90), ("135..180", 180), ("-180..-135", 180), ("-135..-45", -90)]


ECHELLE_ENTITE = {}
EMPRISE = {}


def cadrage(modele):
    """Largeur et hauteur de cadrage d'un objet ; sans elles, le jeu le dessine même derrière le joueur.
    La boîte part de l'entité vers le haut (le jeu l'élargit de 0,5 bloc) : un objet qui pend plus bas n'en reçoit pas."""
    r, haut, bas = EMPRISE[modele]
    if bas < -0.501 or modele.startswith("lyre_tete"):
        return None
    return round(2 * r + 0.2, 2), round(max(haut, 0) + 0.2, 2)


def summon(modele, tags, dy=0.0, rot=None):
    r = "{rot}"
    k = ECHELLE_ENTITE.get(modele, 1)
    c = cadrage(modele)
    boite = f'width:{c[0]}f,height:{c[1]}f,' if c else ""
    return (f'summon item_display ~0.5 ~{0.5 + dy} ~0.5 {{Tags:[{",".join(json.dumps(t) for t in tags)}],'
            f'Rotation:[{r}f,0f],item_display:"fixed",view_range:4f,{boite}'
            f'transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],'
            f'translation:[0f,0f,0f],scale:[{k}f,{k}f,{k}f]}},'
            f'item:{{id:"minecraft:paper",count:1,components:{{"minecraft:item_model":"{NS}:{modele}"}}}}}}')


def fonctions_objet(nom, parties):
    """parties : liste de (modèle, tags supplémentaires, décalage vertical en blocs)."""
    f = {}
    f[f"main_{nom}"] = (f"advancement revoke @s only {DP}:pose_{nom}\n"
                        f"advancement revoke @s only {DP}:utilise_{nom}\n"
                        f"scoreboard players set #ray wz_scene 0\n"
                        f"execute anchored eyes positioned ^ ^ ^ run function {DP}:rayon_{nom}\n")
    f[f"rayon_{nom}"] = (
        f"execute if block ~ ~ ~ barrier align xyz unless entity @e[type=item_display,tag=wz_sc_obj,dx=0,dy=0,dz=0]"
        # sur un tapis, l'objet est descendu dans le bloc du dessous : le chercher là aussi (sinon il est posé deux fois)
        f" positioned ~ ~-1 ~ unless entity @e[type=item_display,tag=wz_sc_tapis,dx=0,dy=0,dz=0] positioned ~ ~1 ~"
        f" run return run function {DP}:habiller_{nom}\n"
        f"execute if block ~ ~ ~ barrier run return 0\n"
        f"scoreboard players add #ray wz_scene 1\n"
        f"execute if score #ray wz_scene matches ..140 positioned ^ ^ ^0.05 run function {DP}:rayon_{nom}\n")
    lignes = [f"# (au coin du bloc barrière) pose : {nom}",
              "# sur un tapis, l'objet descend se poser sur le tapis (15/16 de bloc plus bas)"]
    for plage, angle in ROT:
        for (modele, tags, dy) in parties:
            cmd = summon(modele, ["wz_sc_obj", f"wz_sc_{nom}"] + tags, dy).replace("{rot}", str(angle))
            lignes.append(f"execute if entity @s[y_rotation={plage}] unless block ~ ~-1 ~ #minecraft:wool_carpets"
                          f" run {cmd}")
            cmd_t = summon(modele, ["wz_sc_obj", f"wz_sc_{nom}", "wz_sc_tapis"] + tags, dy - 0.9375) \
                .replace("{rot}", str(angle))
            lignes.append(f"execute if entity @s[y_rotation={plage}] if block ~ ~-1 ~ #minecraft:wool_carpets"
                          f" run {cmd_t}")
    f[f"habiller_{nom}"] = "\n".join(lignes) + "\n"
    return f


def avancement(nom, declencheur="minecraft:placed_block"):
    return {
        "criteria": {"pose": {"trigger": declencheur, "conditions": {"location": [{
            "condition": "minecraft:match_tool",
            "predicate": {"items": "minecraft:barrier", "components": {"minecraft:item_model": f"{NS}:{nom}"}}}]}}},
        "rewards": {"function": f"{DP}:main_{nom}"},
    }


def datapack(objets):
    """objets : nom -> (libellé, conseil, parties)."""
    fichiers = {}
    fn = {}
    for nom, (lib, conseil, parties) in objets.items():
        fn.update(fonctions_objet(nom, parties))
        fichiers[f"data/{DP}/advancement/pose_{nom}.json"] = json.dumps(avancement(nom), indent=2, ensure_ascii=False)
        # second déclencheur : sur certains sols (tapis), « bloc posé » ne se déclenche pas
        fichiers[f"data/{DP}/advancement/utilise_{nom}.json"] = json.dumps(
            avancement(nom, "minecraft:item_used_on_block"), indent=2, ensure_ascii=False)

    fn["load"] = ("scoreboard objectives add wz_scene dummy\n"
                  "# débloque les déclencheurs de pose restés accordés (mise à jour, erreur…)\n"
                  + "".join(f"advancement revoke @a only {DP}:pose_{n}\n"
                            f"advancement revoke @a only {DP}:utilise_{n}\n" for n in objets))
    # une boîte de Shulker par catégorie : tout donner d'un coup dépassait la taille de l'inventaire
    def objet(nom, n=4):
        return (f'{{id:"minecraft:barrier",count:{n},components:{{"minecraft:item_model":"{NS}:{nom}",'
                f'"minecraft:item_name":{{text:{json.dumps(objets[nom][0], ensure_ascii=False)},color:"gold"}}}}}}')

    reste = list(objets)
    boites = []
    for cle, titre, couleur, debuts in RANGEMENT:
        noms = [n for n in reste if n.startswith(debuts)]
        reste = [n for n in reste if n not in noms]
        boites.append((cle, titre, couleur, noms))
    assert not reste, f"objets sans boîte : {reste}"
    for cle, titre, couleur, noms in boites:
        assert 0 < len(noms) <= 27, (cle, len(noms))
        contenu = ",".join(f"{{slot:{k},item:{objet(n)}}}" for k, n in enumerate(noms))
        don = (f'give @s {couleur}_shulker_box[item_name={{text:"Matériel : {titre}",color:"gold"}},container=[{contenu}]] 1\n')
        lignes = [{"text": f"{titre} : ", "color": "gold", "bold": True},
                  {"text": "pose la barrière face à l'endroit d'où on regardera l'objet.\n", "color": "gray", "bold": False}]
        for n in noms:
            lignes += [{"text": objets[n][0] + " : ", "color": "yellow", "bold": False},
                       {"text": objets[n][1] + ".\n", "color": "white", "bold": False}]
        fn[f"boite_{cle}"] = don + "tellraw @s " + json.dumps(lignes, ensure_ascii=False) + "\n"
        fn[f"_boite_{cle}"] = don
    for n in objets:      # un seul objet : /function wz_scene:donner/<nom>
        fn[f"donner/{n}"] = (f'give @s barrier[item_model="{NS}:{n}",item_name={{text:{json.dumps(objets[n][0], ensure_ascii=False)},color:"gold"}}] 4\n')
    fn["objets"] = "".join(f"function {DP}:_boite_{b[0]}\n" for b in boites) + "tellraw @s " + json.dumps([
        {"text": "Matériel de scène : ", "color": "gold", "bold": True},
        {"text": f"{len(boites)} boîtes, une par catégorie. Pose-les pour les ouvrir.\n", "color": "white", "bold": False},
        {"text": "Une seule boîte, avec les conseils de pose : ", "color": "gray", "bold": False},
        {"text": f"/function {DP}:boite_" + "|".join(b[0] for b in boites) + "\n", "color": "yellow", "bold": False},
        {"text": "Un seul objet : ", "color": "gray", "bold": False},
        {"text": f"/function {DP}:donner/laser", "color": "yellow", "bold": False}], ensure_ascii=False) + "\n"
    fn["tourner"] = ("# Tourne d'un quart de tour l'objet le plus proche (3 blocs), avec ses parties\n"
                     "execute as @e[type=item_display,tag=wz_sc_obj,tag=!wz_sc_partie,distance=..3,sort=nearest,limit=1] at @s "
                     "run function wz_scene:tourner_ici\n")
    fn["tourner_ici"] = ("# l'objet, ses parties et un éventuel double posé au même endroit\n"
                         "execute align xyz positioned ~0.5 ~0.5 ~0.5 as @e[type=item_display,tag=wz_sc_obj,distance=..0.3] "
                         "at @s run tp @s ~ ~ ~ ~90 0\n")
    fn["retirer"] = ("# Retire l'objet le plus proche (4 blocs) avec son bloc barrière\n"
                     "execute as @e[type=item_display,tag=wz_sc_obj,tag=!wz_sc_partie,distance=..4,sort=nearest,limit=1] "
                     "at @s run function wz_scene:retirer_ici\n")
    fn["retirer_ici"] = ("# l'objet, ses parties et un éventuel double posé au même endroit (@s en dernier)\n"
                         "execute if entity @s[tag=!wz_sc_tapis] if block ~ ~ ~ barrier run setblock ~ ~ ~ air\n"
                         "execute if entity @s[tag=wz_sc_tapis] if block ~ ~1 ~ barrier run setblock ~ ~1 ~ air\n"
                         "execute align xyz positioned ~0.5 ~0.5 ~0.5 run kill @e[type=item_display,tag=wz_sc_obj,distance=..0.3]\n"
                         "kill @s\n")
    fn["nettoyer"] = ("# Retire les objets dont le bloc barrière a été cassé à la main\n"
                      "execute as @e[type=item_display,tag=wz_sc_obj,tag=!wz_sc_partie,tag=!wz_sc_tapis] at @s "
                      "unless block ~ ~ ~ barrier run function wz_scene:retirer_ici\n"
                      "execute as @e[type=item_display,tag=wz_sc_obj,tag=!wz_sc_partie,tag=wz_sc_tapis] at @s "
                      "unless block ~ ~1 ~ barrier run function wz_scene:retirer_ici\n"
                      'tellraw @s {"text":"Matériel orphelin retiré.","color":"gold"}\n')
    lignes = ["# À lancer une fois près de la scène : le matériel déjà posé n'est plus dessiné quand il est hors champ"]
    for nom, (lib, conseil, parties) in objets.items():
        for modele, tags, dy in parties:
            c = cadrage(modele)
            if not c:
                continue
            filtre = "tag=!wz_sc_partie" if "wz_sc_partie" not in tags else "tag=wz_sc_partie"
            lignes.append(f"execute as @e[type=item_display,tag=wz_sc_{nom},{filtre}] run data merge entity @s {{width:{c[0]}f,height:{c[1]}f}}")
    lignes.append('tellraw @s {"text":"Matériel de scène optimisé.","color":"gold"}')
    fn["optimiser"] = "\n".join(lignes) + "\n"
    fn["aide"] = ('tellraw @s [{"text":"Matériel de scène\\n","color":"gold","bold":true},'
                  '{"text":"/function wz_scene:objets — donne le matériel, rangé en boîtes\\n/function wz_scene:donner/<objet> — un seul objet\\n'
                  '/function wz_scene:tourner | retirer | nettoyer","color":"yellow","bold":false}]\n')

    for k, v in fn.items():
        fichiers[f"data/{DP}/function/{k}.mcfunction"] = v
    fichiers["data/minecraft/tags/function/load.json"] = json.dumps({"values": [f"{DP}:load"]}, indent=2)
    fichiers["pack.mcmeta"] = json.dumps({"pack": {"description": "Matériel de scène du concert (Wôzorfôz)",
                                                   "pack_format": 88, "min_format": 88, "max_format": 88}},
                                         indent=2, ensure_ascii=False)
    chemin = os.path.join(RACINE, "datapacks", f"{DP}.zip")
    with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as z:
        for nom in sorted(fichiers):
            z.writestr(nom, fichiers[nom])
    return chemin, len(fichiers)


# ============================================================== principal

def main():
    os.makedirs(f"{ASSETS}/textures/item/scene", exist_ok=True)
    for k, fn in TEXTURES.items():
        Image.fromarray(fn()).save(f"{ASSETS}/textures/item/scene/{k}.png")

    modeles = {}
    for nom, (fn, lib, susp, conseil) in CATALOGUE.items():
        modeles[nom] = construire(fn)
    for nom, fn in ANNEXES.items():
        modeles[nom] = construire(fn)
    for nom, (lettre, h, lib) in NEONS.items():
        modeles[nom] = construire(lambda l=lettre, h=h: lettre_neon(l, h))
    # variantes suspendues : retournées autour du haut du bloc barrière (y = 16)
    modeles["lyre_suspendue"] = miroir_y(modeles["lyre_socle"], 8)
    modeles["lyre_tete_suspendue"] = miroir_y(modeles["lyre_tete"], 8)
    modeles["par_suspendu"] = miroir_y(modeles["par_led"], 8)
    modeles["laser_suspendu"] = miroir_y(modeles["laser"], 8)
    for nom in ("wash", "decoupe", "blinder"):
        modeles[f"{nom}_suspendu"] = miroir_y(modeles[nom], 8)
        modeles[f"optique_{nom}_suspendu"] = miroir_y(modeles[f"optique_{nom}"], 8)

    echelles = {}
    total = [0, 0]
    for nom, els in modeles.items():
        EMPRISE[nom] = emprise(els)
        total[0] += sum(len(e["faces"]) for e in els)
        els = modeles[nom] = sans_faces_cachees(els)
        total[1] += sum(len(e["faces"]) for e in els)
        _, s, k = exporter(els, nom)
        echelles[nom] = (round(s, 3), k)
        ECHELLE_ENTITE[nom] = k

    objets = {}
    for nom, (fn, lib, susp, conseil) in CATALOGUE.items():
        parties = [(nom, [], 0.0)]
        if nom == "lyre_socle":
            parties.append(("lyre_tete", ["wz_sc_partie", "wz_sc_lyre_tete"], 0.125))
        if nom in OPTIQUES:
            parties.append((OPTIQUES[nom], ["wz_sc_partie", "wz_sc_optique"], 0.0))
        if nom == "dj_booth":
            parties.append(("dj_booth_facade", ["wz_sc_partie", "wz_sc_neon"], 0.0))
        objets[nom] = (lib, conseil, parties)
    for nom, (lettre, h, lib) in NEONS.items():
        objets[nom] = (lib, "face au public ; pose les lettres côte à côte, de gauche à droite", [(nom, ["wz_sc_neon"], 0.0)])
    for nom, lib in (("wash", "Projecteur wash (suspendu)"), ("decoupe", "Découpe (suspendue)"),
                     ("blinder", "Blinder 4 lampes (suspendu)")):
        objets[f"{nom}_suspendu"] = (lib, "barrière SOUS la poutre, face à ce qu'il éclaire",
                                     [(f"{nom}_suspendu", [], 0.0),
                                      (f"optique_{nom}_suspendu", ["wz_sc_partie", "wz_sc_optique"], 0.0)])
    objets["lyre_suspendue"] = ("Lyre asservie (suspendue)", "barrière SOUS la poutre, face au public",
                                [("lyre_suspendue", [], 0.0),
                                 ("lyre_tete_suspendue", ["wz_sc_partie", "wz_sc_lyre_tete"], -0.125)])
    objets["par_suspendu"] = ("Projecteur PAR LED (suspendu)", "barrière SOUS la poutre", [("par_suspendu", [], 0.0)])
    objets["laser_suspendu"] = ("Laser de scène (suspendu)", "barrière SOUS la poutre, face au public", [("laser_suspendu", [], 0.0)])
    print("faces : %d -> %d" % tuple(total))
    chemin, n = datapack(objets)
    print(f"{len(modeles)} modèles, échelles : {echelles}")
    print(f"datapack : {chemin} ({n} fichiers)")
    return modeles


if __name__ == "__main__":
    main()
