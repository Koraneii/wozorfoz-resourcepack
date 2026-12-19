"""Propositions de chaînes pour la porte scellée (coordonnées de conception de la porte : 48 de large)."""
import math
import numpy as np
import modeles_couronne as mc

ROT_OK = (-45, -22.5, 0, 22.5, 45)
ANCRES = ((9.2, 12.4), (38.8, 12.4), (9.2, 42.1), (38.8, 42.1))
ZC = 2.9            # plan des chaînes, devant la plaque du sceau (z 3.6)


def fer_chaine(n=16, g=5):
    r = np.random.default_rng(g)
    y, x = np.mgrid[0:n, 0:n]
    v = 0.75 + 0.35 * np.exp(-((y - n * 0.35) ** 2) / 10) + 0.06 * r.normal(0, 1, (n, n))
    c = np.array([62, 60, 64], float)[None, None] * v[..., None]
    rouille = r.random((n, n)) < 0.07
    c[rouille] = (88, 52, 34)
    a = np.zeros((n, n, 4), np.uint8); a[..., :3] = np.clip(c, 0, 255); a[..., 3] = 255
    return a


def _rot(ang, o):
    return {"angle": ang, "axis": "z", "origin": [round(o[0], 3), round(o[1], 3), round(o[2], 3)]} if ang else None


def maillon(cx, cy, z, plat, rot, L=3.4, H=2.1, e=0.5, tex="fer_chaine"):
    """maillon ovale (4 barres) le long de x ; plat = dans le plan de la porte, sinon de chant."""
    if plat:
        mc.box([cx - L / 2 + e, cy + H / 2 - e, z - e / 2], [cx + L / 2 - e, cy + H / 2, z + e / 2], tex, rot)
        mc.box([cx - L / 2 + e, cy - H / 2, z - e / 2], [cx + L / 2 - e, cy - H / 2 + e, z + e / 2], tex, rot)
        mc.box([cx - L / 2, cy - H / 2 + e * 0.5, z - e / 2], [cx - L / 2 + e, cy + H / 2 - e * 0.5, z + e / 2], tex, rot)
        mc.box([cx + L / 2 - e, cy - H / 2 + e * 0.5, z - e / 2], [cx + L / 2, cy + H / 2 - e * 0.5, z + e / 2], tex, rot)
    else:
        mc.box([cx - L / 2 + e, cy - e / 2, z - H / 2], [cx + L / 2 - e, cy + e / 2, z - H / 2 + e], tex, rot)
        mc.box([cx - L / 2 + e, cy - e / 2, z + H / 2 - e], [cx + L / 2 - e, cy + e / 2, z + H / 2], tex, rot)
        mc.box([cx - L / 2, cy - e / 2, z - H / 2 + e * 0.5], [cx - L / 2 + e, cy + e / 2, z + H / 2 - e * 0.5], tex, rot)
        mc.box([cx + L / 2 - e, cy - e / 2, z - H / 2 + e * 0.5], [cx + L / 2, cy + e / 2, z + H / 2 - e * 0.5], tex, rot)


def chaine_droite(p0, p1, z, pas=2.45, phase=0):
    """chaîne tendue de p0 à p1 (angle arrondi à un angle permis)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ang = math.degrees(math.atan2(dy, dx))
    ang_ok = min(ROT_OK, key=lambda a: abs(a - ang))
    L = math.hypot(dx, dy)
    n = max(1, int(L / pas))
    o = (p0[0], p0[1], z)
    for k in range(n):
        maillon(p0[0] + pas * (k + 0.5), p0[1], z, (k + phase) % 2 == 0, _rot(ang_ok, o))


def piton(x, y, z_mur=5.4, z=ZC):
    """platine rivetée et gros anneau scellés dans la pierre."""
    mc.box([x - 1.6, y - 1.6, z + 0.6], [x + 1.6, y + 1.6, z_mur + 0.4], "fer_chaine")
    for dx in (-1.1, 1.1):
        for dy in (-1.1, 1.1):
            mc.box([x + dx - 0.25, y + dy - 0.25, z + 0.35], [x + dx + 0.25, y + dy + 0.25, z + 0.6], "fer_chaine")
    maillon(x, y, z, False, None, L=2.6, H=2.6, e=0.55)


# ---------------------------------------------------------------- A : X de vrais maillons
def proposition_a():
    mc.EL.clear()
    for (x0, y0), (x1, y1) in (((9.2, 12.4), (38.8, 42.1)), ((9.2, 42.1), (38.8, 12.4))):
        # chaîne posée sur l'axe x puis tournée de ±45° autour de l'ancre
        L = math.hypot(x1 - x0, y1 - y0)
        ang = 45 if y1 > y0 else -45
        o = (x0, y0, ZC)
        n = int((L - 1) / 2.45)
        for k in range(n):
            maillon(x0 + 1.6 + 2.45 * k, y0, ZC - (0.4 if ang < 0 else 0), k % 2 == 0, _rot(ang, o))
    for x, y in ANCRES:
        piton(x, y)
    return list(mc.EL)


# ---------------------------------------------------------------- B : chaînes lâches qui retombent vers un cadenas
def chaine_polyligne(points, z):
    for p0, p1 in zip(points, points[1:]):
        chaine_droite(p0, p1, z)


def cadenas(x, y, z=ZC - 0.3):
    mc.box([x - 3, y - 6, z - 1.2], [x + 3, y - 1, z + 1.2], "fer_chaine")      # corps
    mc.box([x - 3.3, y - 4, z - 1.3], [x + 3.3, y - 3.4, z + 1.3], "fer_chaine")  # cerclage
    mc.box([x - 0.5, y - 3.2, z - 1.4], [x + 0.5, y - 2.0, z - 1.2], "sceau_or")  # entrée de clé
    for dx in (-2.3, 1.6):                                                        # anse
        mc.box([x + dx, y - 1, z - 0.35], [x + dx + 0.7, y + 2.2, z + 0.35], "fer_chaine")
    mc.box([x - 2.3, y + 2.2, z - 0.35], [x + 2.3, y + 2.9, z + 0.35], "fer_chaine")


def proposition_b():
    mc.EL.clear()
    c = (24, 17.5)                # cadenas sous le sceau
    for (x, y) in ANCRES:
        s = 1 if x < 24 else -1
        if y > 30:               # ancres hautes : la chaîne descend en deux pentes vers le cadenas
            pts = [(x, y), (x + s * 7, y - 7), (c[0] - s * 1.5, c[1] + 2.5)]
        else:                    # ancres basses : elle remonte en pente douce
            pts = [(x, y), (x + s * 8, y + 3.3), (c[0] - s * 1.5, c[1] + 2.5)]
        if s < 0:
            pts = [(b[0], b[1]) for b in pts][::-1]
        chaine_polyligne(pts, ZC)
    for x, y in ANCRES:
        piton(x, y)
    cadenas(*c)
    return list(mc.EL)


# ---------------------------------------------------------------- C : bandes de fer rivetées en X + cadenas
def proposition_c():
    mc.EL.clear()
    for (x0, y0), ang in (((9.2, 12.4), 45), ((9.2, 42.1), -45)):
        o = (x0, y0, ZC)
        L = 42
        mc.box([x0 - 1, y0 - 1.5, ZC - 0.35], [x0 + L, y0 + 1.5, ZC + 0.35], "fer_chaine", _rot(ang, o))
        for k in range(1, 14):
            x = x0 + k * 3
            mc.box([x - 0.35, y0 - 0.35, ZC - 0.65], [x + 0.35, y0 + 0.35, ZC - 0.35], "fer_chaine", _rot(ang, o))
    for x, y in ANCRES:
        mc.box([x - 2, y - 2, ZC], [x + 2, y + 2, 5.8], "fer_chaine")
    cadenas(24, 17.5)
    return list(mc.EL)


# ---------------------------------------------------------------- D : quatre tirants qui tiennent le sceau aux coins
def proposition_d():
    mc.EL.clear()
    coins = {(9.2, 12.4): (17.2, 20.2), (38.8, 12.4): (30.8, 20.2), (9.2, 42.1): (17.2, 33.8), (38.8, 42.1): (30.8, 33.8)}
    for (x0, y0), (x1, y1) in coins.items():
        # toujours tracée de gauche à droite (rotation autour de l'extrémité gauche)
        (ax, ay), (bx, by) = sorted(((x0, y0), (x1, y1)))
        ang = 45 if by > ay else -45
        L = math.hypot(bx - ax, by - ay)
        n = int((L - 0.8) / 2.45)
        o = (ax, ay, ZC)
        for k in range(n):
            maillon(ax + 1.4 + 2.45 * k, ay, ZC, k % 2 == 0, _rot(ang, o))
        # anneau rivé au coin de la plaque
        mc.box([x1 - 1.2, y1 - 1.2, 3.3], [x1 + 1.2, y1 + 1.2, 3.6], "fer_chaine")
        maillon(x1, y1, ZC, False, None, L=2.2, H=2.2, e=0.5)
    for x, y in ANCRES:
        piton(x, y)
    return list(mc.EL)
