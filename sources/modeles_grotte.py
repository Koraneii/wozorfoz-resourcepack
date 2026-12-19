"""Décor de l'antre du wendigo : racines pendantes, champignons blafards, restes de victimes,
carcasses suspendues, griffures et sang (coordonnées : 16 = 1 bloc, centre du bloc = 8,8,8)."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import modeles_couronne as mc
from render_mc import _rot

NS = "wozorfoz"
T = {}          # textures générées : nom -> RGBA
EMI = {}        # cartes émissives labPBR (_s) : nom -> alpha d'émission


# ================================================================== textures
def _rgba(c):
    out = np.zeros(c.shape[:2] + (4,), np.uint8)
    out[..., :3] = np.clip(c, 0, 255)
    out[..., 3] = 255
    return out


def _bruit(n, g, s=1.0):
    return np.random.default_rng(g).normal(0, s, (n, n))


def racine(n=32, g=11, base=(70, 54, 40)):
    y, x = np.mgrid[0:n, 0:n]
    r = np.random.default_rng(g)
    stries = np.sin(x * 1.9 + np.sin(y / 3.0) * 1.4 + r.normal(0, 0.25, (n, n))) * 0.5 + 0.5
    v = 0.72 + 0.28 * stries + 0.06 * r.normal(0, 1, (n, n))
    c = np.array(base, float)[None, None] * v[..., None]
    im = Image.fromarray(_rgba(c))
    d = ImageDraw.Draw(im)
    for _ in range(3):                                         # nœuds
        cx, cy = r.uniform(4, n - 4), r.uniform(4, n - 4)
        d.ellipse([cx - 2, cy - 1.4, cx + 2, cy + 1.4], outline=(38, 28, 20, 255))
    return np.array(im)


def terre(n=16, g=12):
    v = 1 + 0.12 * _bruit(n, g)
    c = np.array([50, 40, 31], float)[None, None] * v[..., None]
    a = _rgba(c)
    r = np.random.default_rng(g)
    for _ in range(6):
        i, j = r.integers(0, n, 2)
        a[i, j, :3] = (84, 78, 70)
    return a


def radicelles(n=32, g=13):
    """chevelu de radicelles qui pend, découpé (alpha) : pour des plans croisés."""
    S = 4
    im = Image.new("RGBA", (n * S, n * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(g)
    for _ in range(16):
        x = r.uniform(2, n - 2) * S
        y = 0
        l = r.uniform(0.35, 0.95) * n * S
        pts = [(x, y)]
        while y < l:
            y += S * 1.5
            x += r.normal(0, 0.45) * S
            pts.append((x, y))
        col = tuple(int(v) for v in r.choice([(96, 76, 54), (120, 98, 70), (70, 54, 40)])) + (255,)
        d.line(pts, fill=col, width=S)
    return np.array(im.resize((n, n), Image.NEAREST))


def chapeau(n=16, g=21):
    y, x = np.mgrid[0:n, 0:n]
    v = 1 + 0.05 * _bruit(n, g)
    c = np.array([206, 214, 196], float)[None, None] * v[..., None]
    a = _rgba(c)
    r = np.random.default_rng(g)
    for _ in range(9):                                         # taches plus sombres, un peu verdâtres
        i, j = r.integers(0, n, 2)
        a[i, j, :3] = (164, 178, 156)
    return a


def lamelles(n=16, g=22):
    y, x = np.mgrid[0:n, 0:n] + 0.5
    ang = np.arctan2(y - n / 2, x - n / 2)
    v = 0.78 + 0.22 * (np.sin(ang * 14) > 0) + 0.04 * _bruit(n, g)
    c = np.array([176, 178, 160], float)[None, None] * v[..., None]
    return _rgba(c)


def console_tex(n=16, g=95):
    """dessus d'amadouvier : bandes de croissance, blanc cassé terne virant au brun vers la paroi."""
    y, x = np.mgrid[0:n, 0:n]
    bandes = 0.82 + 0.18 * (np.sin(y * 1.6) > 0) + 0.04 * _bruit(n, g)
    c = np.array([150, 144, 126], float)[None, None] * bandes[..., None]
    c[y < 3] = c[y < 3] * 0.7
    return _rgba(c)


def pied(n=16, g=23):
    y, x = np.mgrid[0:n, 0:n]
    v = 0.9 + 0.1 * np.sin(x * 2.3) + 0.04 * _bruit(n, g)
    c = np.array([196, 198, 184], float)[None, None] * v[..., None]
    return _rgba(c)


def mycelium(n=32, g=24):
    S = 4
    im = Image.new("RGBA", (n * S, n * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(g)
    c = n * S / 2
    for _ in range(13):
        a = r.uniform(0, 2 * math.pi)
        x, y = c + r.normal(0, 4 * S), c + r.normal(0, 4 * S)
        pts = [(x, y)]
        for _ in range(int(r.integers(4, 10))):
            a += r.normal(0, 0.6)
            x += math.cos(a) * S * 1.6
            y += math.sin(a) * S * 1.6
            pts.append((x, y))
        d.line(pts, fill=(200, 206, 188, 200), width=S // 2 + 1)
    im = im.resize((n, n), Image.LANCZOS)
    a = np.array(im)
    a[..., 3] = np.where(a[..., 3] > 70, 210, 0)
    return a


def tissu(n=32, g=31, base=(62, 54, 46), trous=True, sang=True):
    y, x = np.mgrid[0:n, 0:n]
    trame = 0.9 + 0.1 * (((x + y) % 2) == 0) + 0.05 * _bruit(n, g)
    c = np.array(base, float)[None, None] * trame[..., None]
    a = _rgba(c)
    r = np.random.default_rng(g)
    if sang:
        for _ in range(3):
            cx, cy, rr = r.uniform(0, n), r.uniform(0, n), r.uniform(3, 7)
            m = (x - cx) ** 2 + ((y - cy) * 1.3) ** 2 < rr ** 2 * (0.7 + 0.3 * r.random((n, n)))
            a[m, :3] = (a[m, :3] * 0.35 + np.array([88, 10, 10]) * 0.65).astype(np.uint8)
    if trous:                                                  # déchirures
        for _ in range(4):
            cx, cy, rr = r.uniform(0, n), r.uniform(0, n), r.uniform(1.5, 3.5)
            m = (x - cx) ** 2 + (y - cy) ** 2 < rr ** 2 * (0.6 + 0.6 * r.random((n, n)))
            a[m, 3] = 0
        bord = r.random((n, n)) < 0.35                         # effilochage des bords
        a[0, bord[0], 3] = 0
        a[-1, bord[1], 3] = 0
        a[bord[2], 0, 3] = 0
        a[bord[3], -1, 3] = 0
    return a


def cuir(n=16, g=41):
    v = 1 + 0.07 * _bruit(n, g)
    c = np.array([92, 60, 36], float)[None, None] * v[..., None]
    a = _rgba(c)
    a[1, ::2, :3] = (150, 126, 92)                             # couture
    a[n - 2, ::2, :3] = (150, 126, 92)
    return a


def fer(n=16, g=51, base=(112, 110, 106), rouille=0.12):
    v = 1 + 0.06 * _bruit(n, g)
    c = np.array(base, float)[None, None] * v[..., None]
    a = _rgba(c)
    r = np.random.default_rng(g)
    m = r.random((n, n)) < rouille
    a[m, :3] = (104, 60, 34)
    return a


def fer_griffe(n=32, g=52):
    a = fer(n, g)
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)
    for k in range(3):                                         # trois griffures qui ont fendu le métal
        x0 = 8 + k * 6
        d.line([(x0, 3), (x0 + 5, n - 4)], fill=(20, 18, 18, 255), width=2)
        d.line([(x0 + 1, 3), (x0 + 6, n - 4)], fill=(170, 166, 158, 255), width=1)
    return np.array(im)


def bois(n=16, g=61):
    y, x = np.mgrid[0:n, 0:n]
    v = 0.86 + 0.14 * np.sin(y * 1.2 + np.sin(x / 2.5) * 2) + 0.04 * _bruit(n, g)
    c = np.array([94, 72, 48], float)[None, None] * v[..., None]
    return _rgba(c)


def verre_suie(n=16, g=71):
    v = 1 + 0.15 * _bruit(n, g)
    a = np.zeros((n, n, 4), np.uint8)
    a[..., :3] = np.clip(np.array([52, 50, 46])[None, None] * v[..., None], 0, 255)
    a[..., 3] = 170
    return a


def corde(n=16, g=81):
    y, x = np.mgrid[0:n, 0:n]
    v = 0.78 + 0.22 * (((x + y) // 2) % 3 != 0) + 0.05 * _bruit(n, g)
    c = np.array([128, 102, 66], float)[None, None] * v[..., None]
    return _rgba(c)


def viande(n=32, g=91, sec=False):
    y, x = np.mgrid[0:n, 0:n]
    r = np.random.default_rng(g)
    fibres = 0.85 + 0.15 * np.sin(y * 1.3 + np.sin(x / 4) * 2)
    c = np.array([118, 26, 24] if not sec else [86, 22, 20], float)[None, None] * fibres[..., None]
    c *= (1 + 0.08 * r.normal(0, 1, (n, n)))[..., None]
    gras = np.sin(x / 3.1 + y / 7 + r.normal(0, 0.2, (n, n))) > 0.86
    c[gras] = (196, 168, 140)
    return _rgba(c)


def viande_cotes(n=32, g=92):
    a = viande(n, g, sec=True)
    for k in range(5):                                         # côtes à nu
        y0 = 3 + k * 6
        a[y0:y0 + 2, 2:n - 2, :3] = (206, 194, 168)
        a[y0 + 2, 2:n - 2, :3] = (70, 18, 16)
    return a


def sabot(n=16, g=93):
    v = 1 + 0.08 * _bruit(n, g)
    return _rgba(np.array([36, 30, 28], float)[None, None] * v[..., None])


# ---------------------------------------------------------------- marques (plans 64 px)
N = 64
SS = 4


def _vers_rgba(m, col, alpha=235, seuil=0.45, g=0, var=0.3):
    a = np.array(m.resize((N, N), Image.LANCZOS), float) / 255
    rng = np.random.default_rng(g)
    out = np.zeros((N, N, 4), np.uint8)
    out[..., :3] = np.clip(np.array(col, float) * (1 - var / 2 + var * rng.random((N, N)))[..., None], 0, 255)
    out[..., 3] = np.where(a > seuil, alpha, 0)
    return out


def griffes(g):
    """3 ou 4 entailles parallèles, un peu courbes : fond noir, bords raclés clairs."""
    r = np.random.default_rng(g)
    M = N * SS
    fond = Image.new("L", (M, M), 0)
    bord = Image.new("L", (M, M), 0)
    df, db = ImageDraw.Draw(fond), ImageDraw.Draw(bord)
    nb = int(r.integers(3, 5))
    incl = r.uniform(-0.35, 0.35)
    for k in range(nb):
        x0 = M * (0.28 + 0.15 * k) + r.normal(0, M * 0.01)
        y0 = M * (0.12 + r.uniform(0, 0.08))
        L = M * r.uniform(0.6, 0.78)
        pts = []
        for i in range(25):
            t = i / 24
            pts.append((x0 + incl * L * t + M * 0.05 * math.sin(t * math.pi), y0 + L * t))
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            t = i / 24
            w = M * 0.03 * math.sin(math.pi * (0.08 + 0.84 * t)) + 2   # effilé aux deux bouts
            db.line([p, q], fill=255, width=int(w * 2.1))
            df.line([p, q], fill=255, width=int(w))
    a_b = np.array(bord.resize((N, N), Image.LANCZOS), float) / 255
    a_f = np.array(fond.resize((N, N), Image.LANCZOS), float) / 255
    out = np.zeros((N, N, 4), np.uint8)
    rb = np.random.default_rng(g + 1).random((N, N))
    out[a_b > 0.35] = (150, 142, 128, 255)
    out[(a_b > 0.35) & (rb < 0.25)] = (178, 170, 154, 255)
    out[a_f > 0.4] = (16, 13, 12, 255)
    out[(a_f > 0.4) & (rb < 0.15)] = (52, 12, 10, 255)       # un peu de sang au fond
    return out


def sang_trainee(g):
    """traînée de doigts qui glissent vers le bas (quelqu'un qu'on a tiré)."""
    r = np.random.default_rng(g)
    M = N * SS
    m = Image.new("L", (M, M), 0)
    d = ImageDraw.Draw(m)
    for k in range(4):
        x = M * (0.3 + 0.12 * k) + r.normal(0, M * 0.01)
        y = M * 0.15 + r.uniform(0, M * 0.06)
        w = M * r.uniform(0.04, 0.06)
        pts = [(x, y)]
        for _ in range(16):
            y += M * 0.04
            x += r.normal(0, M * 0.006)
            pts.append((x, y))
        d.line(pts, fill=255, width=int(w))
        w2 = w * 0.6
        d.ellipse([x - w2, y - w2, x + w2, y + w2 * 1.6], fill=255)
    for k in range(5):                                         # amas sombre là où la main s'est posée
        x, y = M * (0.32 + 0.09 * k) + r.normal(0, M * 0.02), M * 0.17 + r.normal(0, M * 0.02)
        d.ellipse([x - M * 0.05, y - M * 0.04, x + M * 0.05, y + M * 0.05], fill=255)
    return _vers_rgba(m, (96, 10, 10), g=g)


def sang_main(g):
    """empreinte de main qui a glissé."""
    r = np.random.default_rng(g)
    M = N * SS
    m = Image.new("L", (M, M), 0)
    d = ImageDraw.Draw(m)
    cx, cy = M * 0.5, M * 0.42
    d.ellipse([cx - M * 0.13, cy - M * 0.1, cx + M * 0.13, cy + M * 0.16], fill=255)
    for k, (ang, l) in enumerate(((-30, 0.2), (-10, 0.25), (5, 0.26), (20, 0.23), (62, 0.16))):
        a = math.radians(ang - 90)
        x0 = cx + math.cos(a) * M * 0.09
        y0 = cy + math.sin(a) * M * 0.09
        x1 = cx + math.cos(a) * M * (0.09 + l)
        y1 = cy + math.sin(a) * M * (0.09 + l)
        d.line([(x0, y0), (x1, y1)], fill=255, width=int(M * 0.055))
        d.ellipse([x1 - M * 0.028, y1 - M * 0.028, x1 + M * 0.028, y1 + M * 0.028], fill=255)
    for _ in range(4):                                         # glissement et coulures
        x = cx + r.uniform(-M * 0.11, M * 0.11)
        y0 = cy + M * 0.12
        d.line([(x, y0), (x + r.normal(0, M * 0.01), y0 + r.uniform(M * 0.1, M * 0.3))], fill=255, width=int(M * 0.02))
    return _vers_rgba(m, (90, 9, 10), g=g)


def sang_eclaboussure(g, sol=False):
    r = np.random.default_rng(g)
    M = N * SS
    m = Image.new("L", (M, M), 0)
    d = ImageDraw.Draw(m)
    c = M / 2
    R = M * (0.22 if sol else 0.14)
    for _ in range(14):                                        # masse irrégulière
        x, y = c + r.normal(0, R * 0.4), c + r.normal(0, R * 0.4)
        rr = R * r.uniform(0.35, 0.7)
        d.ellipse([x - rr, y - rr * (0.8 if sol else 1), x + rr, y + rr * (0.8 if sol else 1)], fill=255)
    for _ in range(26):                                        # gouttelettes
        a = r.uniform(0, 2 * math.pi)
        dist = R * r.uniform(1.1, 2.0)
        x, y = c + math.cos(a) * dist, c + math.sin(a) * dist
        rr = M * r.uniform(0.006, 0.02)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)
    if not sol:
        for _ in range(5):
            x = c + r.uniform(-R, R)
            y0 = c + r.uniform(0, R * 0.6)
            d.line([(x, y0), (x, y0 + r.uniform(M * 0.08, M * 0.25))], fill=255, width=int(M * 0.018))
    col = (70, 8, 9) if sol else (92, 10, 10)
    return _vers_rgba(m, col, g=g)


def generer_textures():
    T["racine"] = racine()
    T["racine_clair"] = racine(32, 14, (110, 90, 66))
    T["terre"] = terre()
    T["radicelles"] = radicelles()
    T["chapeau"] = chapeau()
    T["lamelles"] = lamelles()
    T["pied"] = pied()
    T["mycelium"] = mycelium()
    T["tissu"] = tissu()
    T["tissu_cape"] = tissu(32, 33, (74, 28, 24))
    T["cuir"] = cuir()
    T["fer"] = fer()
    T["fer_clair"] = fer(16, 53, (150, 148, 142), 0.06)
    T["fer_griffe"] = fer_griffe()
    T["bois"] = bois()
    T["verre_suie"] = verre_suie()
    T["corde"] = corde()
    T["viande"] = viande()
    T["viande_cotes"] = viande_cotes()
    T["sabot"] = sabot()
    T["console"] = console_tex()
    T["pores"] = _rgba(np.array([120, 112, 96], float)[None, None] * (1 + 0.08 * _bruit(16, 96))[..., None])
    T["gras"] = _rgba(np.array([200, 176, 150], float)[None, None] * (1 + 0.05 * _bruit(16, 94))[..., None])
    for v in (1, 2, 3):
        T[f"griffes_{v}"] = griffes(300 + v)
        T[f"sang_sol_{v}"] = sang_eclaboussure(330 + v, sol=True)
    T["sang_mur_1"] = sang_trainee(311)
    T["sang_mur_2"] = sang_eclaboussure(314)
    T["sang_mur_3"] = sang_eclaboussure(313)
    T["flaque"] = sang_eclaboussure(340, sol=True)
    T["inscription_gravee"] = inscription(False)
    T["inscription_sang"] = inscription(True)
    # émission (labPBR, alpha du _s) : les champignons luisent faiblement
    EMI.update({"chapeau": 120, "lamelles": 80, "pied": 45, "mycelium": 60, "console": 35, "pores": 55})


DOSSIER = "grotte"
EXTERNES = {"os": "nature/wendigo_os_sale", "fourrure": "nature/fourrure_brun",
            "chaine": "sanctuaire/chaine"}
PLEIN = ("radicelles", "mycelium", "flaque", "chaine")


# ================================================================== géométrie
def B(f, t, tex, rot=None, faces=mc.FACES, uv_plein=False):
    e = mc.box(f, t, tex, rot, faces=faces)
    if uv_plein or tex in PLEIN:
        for fd in e["faces"].values():
            fd["uv"] = [0, 0, 16, 16]
    return e


def _fin(p, L, axe, ang):
    """extrémité basse d'un segment vertical de longueur L pivotant en p."""
    if not ang:
        return np.array([p[0], p[1] - L, p[2]])
    return _rot(np.array([p[0], p[1] - L, p[2]], float), {"angle": ang, "axis": axe, "origin": list(p)})


def segment(p, L, w, axe, ang, tex):
    x, y, z = p
    rot = {"angle": ang, "axis": axe, "origin": [round(x, 3), round(y, 3), round(z, 3)]} if ang else None
    B([x - w / 2, y - L - w * 0.3, z - w / 2], [x + w / 2, y + w * 0.3, z + w / 2], tex, rot)
    return _fin(p, L, axe, ang)


def brin(x, z, y, longueur, w0, w1, r, tex="racine", ymin=-15.5):
    """racine qui pend en segments coudés, de plus en plus fine."""
    p = np.array([x, y, z], float)
    reste = longueur
    n = max(2, int(longueur / 4))
    axe = r.choice(["x", "z"])
    for i in range(n):
        L = min(reste, r.uniform(3, 5))
        if L <= 0.5 or p[1] - L < ymin:
            break
        w = w0 + (w1 - w0) * i / max(1, n - 1)
        ang = float(r.choice([-22.5, 0, 22.5], p=[0.35, 0.3, 0.35]))
        if r.random() < 0.4:
            axe = "z" if axe == "x" else "x"
        p = segment(p, L, w, axe, ang, tex if i < n - 1 else "racine_clair")
        reste -= L
    return p


def plans_croises(cx, cz, y0, y1, taille, tex, ang=45):
    h = taille / 2
    for a in (ang, -ang):
        B([cx - h, y0, cz], [cx + h, y1, cz], tex, {"angle": a, "axis": "y", "origin": [cx, y0, cz]},
          faces=("north", "south"), uv_plein=True)


def racines(graine):
    mc.EL.clear()
    r = np.random.default_rng(graine)
    for _ in range(5):                                        # motte de terre irrégulière collée au plafond
        cx, cz = r.uniform(5, 11), r.uniform(5, 11)
        hx, hz = r.uniform(2.5, 5), r.uniform(2.5, 5)
        B([cx - hx, 16 - r.uniform(0.8, 2.2), cz - hz], [cx + hx, 16, cz + hz], "terre")
    nb = 6 if graine % 2 else 8
    for k in range(nb):
        a = 2 * math.pi * k / nb + r.normal(0, 0.3)
        rad = r.uniform(1, 4.5)
        x, z = 8 + math.cos(a) * rad, 8 + math.sin(a) * rad
        long_ = r.uniform(16, 29) if k % 3 == 0 else r.uniform(8, 18)
        brin(x, z, 15, long_, r.uniform(1.4, 2.2), 0.5, r)
    for _ in range(2):
        plans_croises(r.uniform(5, 11), r.uniform(5, 11), 7, 14.5, 7, "radicelles", ang=float(r.choice([22.5, 45])))
    return list(mc.EL)


def champignon(x, z, y0, h, rc, r, incl=None):
    w = max(0.8, rc * 0.32)
    axe = r.choice(["x", "z"])
    ang = incl if incl is not None else float(r.choice([-22.5, 0, 0, 22.5]))
    rot = {"angle": ang, "axis": axe, "origin": [x, y0, z]} if ang else None
    B([x - w / 2, y0, z - w / 2], [x + w / 2, y0 + h + 0.4, z + w / 2], "pied", rot)
    top = _rot(np.array([x, y0 + h, z]), rot) if rot else np.array([x, y0 + h, z])
    cx, cy, cz = top
    ry = {"angle": float(r.choice([0, 22.5, 45, -22.5])), "axis": "y", "origin": [cx, cy, cz]}
    B([cx - rc, cy, cz - rc], [cx + rc, cy + rc * 0.3, cz + rc], "chapeau", ry,
      faces=("north", "south", "east", "west", "up"))
    B([cx - rc, cy, cz - rc], [cx + rc, cy, cz + rc], "lamelles", ry, faces=("down",), uv_plein=True)
    B([cx - rc * 0.6, cy + rc * 0.3, cz - rc * 0.6], [cx + rc * 0.6, cy + rc * 0.55, cz + rc * 0.6], "chapeau", ry)


def mycene(x, z, h, rc, r):
    """champignon grêle à pied long et chapeau conique (mycène) : le plus inquiétant, en touffe."""
    axe = r.choice(["x", "z"])
    ang = float(r.choice([-22.5, 0, 22.5]))
    rot = {"angle": ang, "axis": axe, "origin": [x, 0, z]} if ang else None
    B([x - 0.3, 0, z - 0.3], [x + 0.3, h + 0.2, z + 0.3], "pied", rot)
    top = _rot(np.array([x, h, z]), rot) if rot else np.array([x, h, z])
    cx, cy, cz = top
    for k, (f, hh) in enumerate(((1.0, 0.45), (0.66, 0.55), (0.34, 0.5))):
        y0 = cy + sum(v for _, v in ((1.0, 0.45), (0.66, 0.55), (0.34, 0.5))[:k]) * rc
        B([cx - rc * f, y0, cz - rc * f], [cx + rc * f, y0 + hh * rc, cz + rc * f], "chapeau", rot and dict(rot, origin=list(map(float, top))),
          faces=("north", "south", "east", "west", "up"))
        if k == 0:
            B([cx - rc, y0, cz - rc], [cx + rc, y0, cz + rc], "lamelles", rot and dict(rot, origin=list(map(float, top))),
              faces=("down",), uv_plein=True)


def champignons(graine):
    mc.EL.clear()
    r = np.random.default_rng(graine)
    B([2, 0.02, 2], [14, 0.02, 14], "mycelium", faces=("up",))
    if graine % 2:                                            # touffe de mycènes
        for k in range(9):
            a, rad = r.uniform(0, 2 * math.pi), r.uniform(0, 4) if k else 0
            mycene(8 + math.cos(a) * rad, 8 + math.sin(a) * rad, r.uniform(3, 9), r.uniform(0.9, 1.6), r)
    else:                                                     # deux chapeaux larges et leur couvée
        for k in range(7):
            a, rad = r.uniform(0, 2 * math.pi), r.uniform(1, 4.5) if k > 1 else r.uniform(0, 2)
            x, z = 8 + math.cos(a) * rad, 8 + math.sin(a) * rad
            if k < 2:
                champignon(x, z, 0, r.uniform(4.5, 7), r.uniform(1.8, 2.5), r, incl=0)
            else:
                mycene(x, z, r.uniform(1.5, 4), r.uniform(0.7, 1.1), r)
    return list(mc.EL)


def console(x, y, larg, prof, ep, r):
    """champignon en console (amadouvier) accroché à la paroi (paroi = z 16) : épais, arrondi, en gradins."""
    z = 16
    ry = {"angle": float(r.choice([0, 22.5, -22.5])), "axis": "y", "origin": [x, y, z]}
    n = 5
    for k in range(n):                                        # demi-dôme : chaque palier plus étroit, moins profond, plus haut
        f = 1 - k / n
        hw = larg / 2 * (0.35 + 0.65 * f ** 0.6)
        d = prof * (0.3 + 0.7 * f ** 0.7)
        y0 = y + k * ep / n
        B([x - hw, y0, z - d], [x + hw, y0 + ep / n + 0.05, z], "console", ry, faces=("north", "east", "west", "up"))
        if k == 0:
            B([x - hw, y0, z - d], [x + hw, y0, z], "pores", ry, faces=("down",), uv_plein=True)


def champignons_paroi(graine=61):
    mc.EL.clear()
    r = np.random.default_rng(graine)
    for (x, y, l, p) in ((5, 2, 7, 4.6), (11, 5.5, 5.4, 3.8), (4.5, 9.5, 4.6, 3.2), (11, 12, 3.6, 2.6)):
        console(x + r.normal(0, 0.4), y, l, p, r.uniform(1.9, 2.5), r)
    return list(mc.EL)


def restes_voyageur():
    mc.EL.clear()
    # cape étalée, déchirée et tachée
    B([0.5, 0, 2], [10, 0.25, 9], "tissu_cape", faces=("up", "north", "south", "east", "west"))
    B([7, 0, 6], [14.5, 0.25, 13], "tissu_cape", {"angle": 22.5, "axis": "y", "origin": [10, 0, 9]},
      faces=("up", "north", "south", "east", "west"))
    B([1, 0.2, 2.4], [7, 0.45, 5], "tissu_cape", {"angle": -22.5, "axis": "x", "origin": [4, 0.2, 5]},
      faces=("up", "down", "north", "south"))                  # pli relevé
    # besace éventrée
    B([9, 0, 2], [14, 3.4, 5], "cuir")
    B([9.1, 0, 0], [13.9, 0.3, 2.2], "cuir", faces=("up", "north", "east", "west"))   # rabat arraché
    B([8.4, 0, 5.2], [9, 0.3, 13], "cuir", {"angle": 22.5, "axis": "y", "origin": [8.7, 0, 5.2]})  # bandoulière
    B([10, 3.4, 2.5], [13, 3.4, 4.5], "tissu", faces=("up",))  # linge qui dépasse
    # lanterne éteinte couchée
    lx, lz = 3.5, 11.5
    B([lx - 2.4, 0, lz - 1.6], [lx - 1.8, 3.2, lz + 1.6], "fer")        # culot
    B([lx + 1.8, 0, lz - 1.6], [lx + 2.4, 3.2, lz + 1.6], "fer")        # chapeau
    B([lx - 1.8, 0.2, lz - 1.2], [lx + 1.8, 2.8, lz + 1.2], "verre_suie")
    for dz in (-1.4, 1.2):
        for dy in (0, 2.8):
            B([lx - 1.8, dy, lz + dz], [lx + 1.8, dy + 0.3, lz + dz + 0.25], "fer")
    B([lx + 2.4, 1.2, lz - 0.6], [lx + 3.6, 2, lz + 0.6], "fer")        # anneau
    # bâton brisé
    B([1, 0, 14.4], [9, 1, 15.4], "bois", {"angle": -22.5, "axis": "y", "origin": [1, 0, 14.4]})
    B([10.5, 0, 9.5], [15.5, 0.9, 10.4], "bois", {"angle": 45, "axis": "y", "origin": [13, 0, 10]})
    B([0.5, 0.02, 0.5], [15.5, 0.02, 15.5], "flaque", faces=("up",))
    return list(mc.EL)


def restes_soldat():
    mc.EL.clear()
    # plastron lacéré
    B([5, 0, 6], [12.5, 1.2, 14], "fer", faces=("north", "south", "east", "west", "down"))
    B([5, 1.2, 6], [12.5, 1.2, 14], "fer_griffe", faces=("up",), uv_plein=True)
    B([5.5, 0, 13.6], [12, 2.2, 14.6], "fer")                  # col
    # casque cabossé, renversé sur le côté
    h = {"angle": 45, "axis": "z", "origin": [3.5, 0, 4]}
    B([1, 0, 1.5], [6, 3.6, 6.5], "fer", h)
    B([0.6, -0.2, 1.1], [6.4, 0.5, 6.9], "fer", h)             # bord
    B([3.2, -1.2, 1.1], [3.8, 1.5, 1.5], "fer", h)             # nasal
    # épée brisée
    rs = {"angle": -22.5, "axis": "y", "origin": [10, 0, 3]}
    B([6, 0.3, 2.4], [13, 0.7, 3.6], "fer_clair", rs)           # lame
    B([13, 0, 1.2], [13.6, 1.2, 4.8], "fer", rs)                # garde
    B([13.6, 0.2, 2.5], [16.6, 0.9, 3.5], "cuir", rs)           # fusée
    B([16.6, 0.1, 2.2], [17.6, 1, 3.8], "fer", rs)              # pommeau
    B([1, 0.3, 9.5], [4.5, 0.7, 10.5], "fer_clair", {"angle": 45, "axis": "y", "origin": [2.5, 0, 10]})  # pointe
    # bouclier fendu en deux
    B([0, 0, 11.5], [5.5, 0.8, 16], "bois", {"angle": 22.5, "axis": "y", "origin": [3, 0, 14]})
    B([0, 0.8, 11.5], [5.5, 1, 12.2], "fer", {"angle": 22.5, "axis": "y", "origin": [3, 0, 14]})
    B([12.5, 0, 9], [16, 0.8, 13.5], "bois", {"angle": -22.5, "axis": "y", "origin": [14, 0, 11]})
    B([12.5, 0, 9], [16, 1, 9.7], "fer", {"angle": -22.5, "axis": "y", "origin": [14, 0, 11]})
    # lambeaux de tunique
    B([6, 0, 0.5], [11, 0.2, 5], "tissu", faces=("up", "north", "south", "east", "west"))
    B([0.5, 0.02, 0.5], [15.5, 0.02, 15.5], "flaque", faces=("up",))
    return list(mc.EL)


def crochet():
    B([6.5, 15.5, 6.5], [9.5, 16, 9.5], "fer")                 # platine sous la voûte
    B([7.6, 12, 7.6], [8.4, 15.5, 8.4], "fer")
    B([7.6, 11.2, 7.6], [10, 12, 8.4], "fer")                  # courbe du crochet
    B([9.2, 12, 7.6], [10, 13.2, 8.4], "fer")


def carcasse_suspendue():
    mc.EL.clear()
    crochet()
    # cordes jusqu'aux pattes arrière, liées en haut
    for x in (6.2, 9.8):
        B([x - 0.35, 7.8, 7.65], [x + 0.35, 11.6, 8.35], "corde",
          {"angle": 22.5 if x < 8 else -22.5, "axis": "z", "origin": [x, 11.6, 8]})
    # pattes arrière (encore couvertes de fourrure), sabots en l'air
    for x, s in ((5.2, 1), (10.8, -1)):
        B([x - 0.8, 8.4, 7.2], [x + 0.8, 9.8, 8.8], "sabot")
        B([x - 0.7, 3, 7.3], [x + 0.7, 8.4, 8.7], "fourrure")
        B([x - 1.1, -1, 6.8], [x + 1.1, 3, 9.2], "viande", {"angle": 22.5 * s, "axis": "z", "origin": [x, 3, 8]})
    # corps écorché, tête en bas : côtes à nu
    B([4.6, -9.5, 5.2], [11.4, -0.5, 10.8], "viande_cotes")
    B([5, -12.5, 5.7], [11, -9.5, 10.3], "viande")             # poitrail
    B([5.2, -8.5, 4.9], [10.8, -2, 5.2], "viande", faces=("north",))  # ventre ouvert, plus sombre
    # pattes avant ballantes
    for x, s in ((4.4, -1), (11.6, 1)):
        B([x - 0.6, -15.6, 7.4], [x + 0.6, -9.5, 8.6], "fourrure",
          {"angle": 22.5 * s, "axis": "z", "origin": [x, -9.5, 8]})
    # cou et tête pendante
    B([6.9, -15, 6.6], [9.1, -12.5, 9.4], "viande")
    B([6.5, -16, 5], [9.5, -14, 10], "fourrure")
    B([7, -16, 3.6], [9, -14.6, 5], "fourrure")                # museau
    return list(mc.EL)


def quartier_suspendu():
    mc.EL.clear()
    crochet()
    B([7.5, 4, 8], [8.5, 11.4, 8], "chaine", faces=("north", "south"))
    B([8, 4, 7.5], [8, 11.4, 8.5], "chaine", faces=("east", "west"))
    B([7.6, 2.5, 7.6], [8.4, 4.4, 8.4], "fer")                 # croc dans la chair
    # cuissot : masse de viande, couche de gras, os qui dépasse
    B([4.6, -7, 5.4], [11.4, 3.2, 10.6], "viande")
    B([5.2, -9, 6], [10.8, -7, 10], "viande")
    B([11.4, -6, 6], [11.9, 2.5, 10], "gras", faces=("east", "up", "down", "north", "south"))  # gras
    B([7.1, -14, 7.1], [8.9, -9, 8.9], "os")
    B([6.4, -15.6, 6.6], [9.6, -13.6, 9.4], "os")              # condyle
    return list(mc.EL)


def carcasse_repas():
    """cerf couché sur le flanc, cage thoracique ouverte et chair à vif : le repas du wendigo."""
    mc.EL.clear()
    B([-6, 0.02, -4], [22, 0.02, 20], "flaque", faces=("up",))
    # flanc encore couvert de fourrure (côté sol), chair arrachée dessus
    B([0, 0, 4], [14, 3, 12], "fourrure")
    B([0.5, 3, 4.5], [13.5, 5.2, 11.5], "viande", faces=("north", "south", "east", "west"))
    B([1, 5.2, 5], [13, 5.2, 11], "viande", faces=("up",))
    # côtes dressées, à nu
    for k in range(6):
        x = 2.5 + k * 1.7
        for z0, z1, a in ((4.6, 5.3, -22.5), (10.7, 11.4, 22.5)):
            B([x, 4.5, z0], [x + 0.7, 8.5, z1], "os", {"angle": a, "axis": "x", "origin": [x, 4.5, (z0 + z1) / 2]})
    B([2, 4.8, 6.5], [12, 6.2, 9.5], "viande_cotes")             # entrailles
    # cou et tête rejetée en arrière
    B([-4, 0.5, 6], [0.5, 3.5, 10], "fourrure", {"angle": 22.5, "axis": "y", "origin": [0, 0, 8]})
    B([-8.5, 0, 5.5], [-4, 3.8, 9.5], "fourrure", {"angle": 22.5, "axis": "y", "origin": [-4, 0, 8]})
    B([-10.5, 0, 6.5], [-8.5, 2.2, 8.7], "sabot", {"angle": 22.5, "axis": "y", "origin": [-4, 0, 8]})
    # pattes raides
    for (x, z, a) in ((1.5, 12, 22.5), (4, 12, -22.5), (11, 12, 22.5), (13, 12, 45)):
        B([x - 0.6, 0.6, z], [x + 0.6, 1.8, z + 7], "fourrure", {"angle": a, "axis": "y", "origin": [x, 0.6, z]})
    # une patte arrachée, rongée, à côté
    B([16, 0, 2], [17.4, 1.4, 9], "viande", {"angle": -45, "axis": "y", "origin": [16.7, 0, 5]})
    B([16.2, 0.2, 9], [17.2, 1.2, 11], "os", {"angle": -45, "axis": "y", "origin": [16.7, 0, 5]})
    return list(mc.EL)


MODELES = {
    "racines_1": lambda: racines(5),
    "racines_2": lambda: racines(8),
    "champignons_1": lambda: champignons(11),
    "champignons_2": lambda: champignons(14),
    "champignons_paroi": champignons_paroi,
    "restes_voyageur": restes_voyageur,
    "restes_soldat": restes_soldat,
    "carcasse_suspendue": carcasse_suspendue,
    "quartier_suspendu": quartier_suspendu,
    "carcasse_repas": carcasse_repas,
}
MARQUES = ["griffes_1", "griffes_2", "griffes_3", "sang_mur_1", "sang_mur_2", "sang_mur_3",
           "sang_sol_1", "sang_sol_2", "sang_sol_3", "inscription_gravee", "inscription_sang"]


def inscription(sang=False, g=401):
    """« NE COURS PAS » gravé à la pierre (ou tracé au doigt dans le sang) par une victime."""
    from PIL import ImageFont
    r = np.random.default_rng(g)
    M = N * SS
    m = Image.new("L", (M, M), 0)
    police = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(M * 0.145))
    for ligne, y in (("NE COURS", 0.28), ("PAS", 0.5)):
        larg = sum(police.getbbox(c)[2] for c in ligne) * 1.05
        x = (M - larg) / 2
        for c in ligne:
            w = police.getbbox(c)[2]
            if c != " ":
                L = Image.new("L", (int(M * 0.3), int(M * 0.3)), 0)
                ImageDraw.Draw(L).text((M * 0.04, 0), c, fill=255, font=police)
                L = L.rotate(r.normal(0, 7), resample=Image.BICUBIC)
                m.paste(255, (int(x + r.normal(0, M * 0.008)), int(M * y + r.normal(0, M * 0.012))), L)
            x += w * 1.05
    if sang:
        d = ImageDraw.Draw(m)
        ys, xs = np.nonzero(np.array(m) > 128)
        for _ in range(7):                                     # coulures, depuis le bas des lettres
            i = r.integers(0, len(xs))
            x = xs[i]
            col = ys[xs == x]
            y0 = col.max() if (col := ys[(xs == x) & (ys > ys[i] - M * 0.12) & (ys < ys[i] + M * 0.15)]).size else ys[i]
            d.line([(x, y0), (x, y0 + r.uniform(M * 0.06, M * 0.2))], fill=255, width=int(M * 0.014))
        return _vers_rgba(m, (94, 10, 10), g=g)
    a_f = np.array(m.resize((N, N), Image.LANCZOS), float) / 255
    bord = np.array(m.filter(ImageFilter.MaxFilter(9)).resize((N, N), Image.LANCZOS), float) / 255
    out = np.zeros((N, N, 4), np.uint8)
    rb = np.random.default_rng(g + 1).random((N, N))
    out[bord > 0.35] = (150, 142, 128, 255)
    out[(bord > 0.35) & (rb < 0.25)] = (178, 170, 154, 255)
    out[a_f > 0.45] = (20, 16, 14, 255)
    return out
