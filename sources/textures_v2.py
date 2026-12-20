"""Textures détaillées (64 px) du nouveau wendigo, et densification des UV pour garder le détail
malgré l'agrandissement (affichage ×3)."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

N = 64


def _bruit(g, echelles=((8, 0.5), (16, 0.3), (32, 0.2))):
    r = np.random.default_rng(g)
    out = np.zeros((N, N))
    for e, w in echelles:
        b = r.normal(0, 1, (N // (N // e) if False else e, e))
        out += w * np.array(Image.fromarray(((b - b.min()) / (np.ptp(b) + 1e-9) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), float) / 255
    return out / sum(w for _, w in echelles)


def _fissures(d, g, n, col, larg=1, long_=(10, 28)):
    r = np.random.default_rng(g)
    for _ in range(n):
        x, y = r.uniform(0, N), r.uniform(0, N)
        a = r.uniform(0, 2 * math.pi)
        pts = [(x, y)]
        for _ in range(int(r.integers(*long_)) // 3):
            a += r.normal(0, 0.55)
            x += math.cos(a) * 3
            y += math.sin(a) * 3
            pts.append((x, y))
        d.line(pts, fill=col, width=larg)


def os_crane(g=1):
    v = _bruit(g)
    base = np.array([210, 199, 174], float)
    c = base[None, None] * (0.86 + 0.2 * v[..., None])
    # taches brunâtres (os sale)
    t = _bruit(g + 7, ((4, 0.6), (8, 0.4)))
    m = t > 0.62
    c[m] = c[m] * 0.78 + np.array([120, 96, 66]) * 0.22
    im = Image.fromarray(np.dstack([np.clip(c, 0, 255).astype(np.uint8), np.full((N, N), 255, np.uint8)]))
    d = ImageDraw.Draw(im)
    _fissures(d, g + 3, 7, (96, 84, 68, 255))                        # fêlures
    return np.array(im)


def peau(g=2, base=(108, 110, 107)):
    v = _bruit(g)
    c = np.array(base, float)[None, None] * (0.8 + 0.34 * v[..., None])
    t = _bruit(g + 5, ((6, 0.5), (12, 0.5)))
    c[t > 0.64] *= 0.82                                              # marbrures
    im = Image.fromarray(np.dstack([np.clip(c, 0, 255).astype(np.uint8), np.full((N, N), 255, np.uint8)]))
    d = ImageDraw.Draw(im)
    _fissures(d, g + 1, 9, (62, 64, 64, 255), 1, (6, 18))              # crevasses de peau sèche
    _fissures(d, g + 2, 4, (70, 78, 96, 255), 1, (12, 30))              # veines bleutées
    a = np.array(im)
    r = np.random.default_rng(g + 9)
    pts = r.random((N, N)) < 0.03
    a[pts, :3] = np.clip(a[pts, :3].astype(int) + 30, 0, 255)          # grain clair
    return a


def peau_tendue(g=3):
    a = peau(g, (140, 138, 128)).astype(float)
    return np.clip(a, 0, 255).astype(np.uint8)


def peau_creuse(g=4):
    a = peau(g, (82, 84, 84)).astype(float)
    return np.clip(a, 0, 255).astype(np.uint8)


def givre(g=5, force=0.7, sang_bout=True):
    a = peau(g).astype(float)
    y = np.arange(N)[:, None] / N
    t = (0.25 + 0.75 * y) * force
    a[..., :3] = a[..., :3] * (1 - t[..., None]) + np.array([196, 222, 236])[None, None] * t[..., None]
    r = np.random.default_rng(g)
    cr = r.random((N, N)) < 0.08 * force
    a[cr, :3] = (236, 246, 252)
    a = np.clip(a, 0, 255).astype(np.uint8)
    if sang_bout:   # bout des doigts trempé, avec des coulures qui remontent irrégulièrement
        y = int(N * 0.82)
        bord = y - (_bruit(g + 2, ((8, 1.0),))[0] * 6).astype(int)
        for x in range(N):
            a[bord[x]:, x, :3] = (np.array([70, 8, 9]) * (0.8 + 0.4 * r.random((N - bord[x], 1)))).astype(np.uint8)
        a[::-1] = _coulures(a[::-1].copy(), g + 4, 6, N - y, (96, 12, 12), (1, 2), (6, 16))
    return a


def plaie(g=6):
    """Plaie ouverte : chair à vif rouge sombre, bords coagulés, os et gras à nu, coulures vers le bas."""
    v = _bruit(g, ((8, 0.6), (32, 0.4)))
    c = np.array([112, 20, 18], float)[None, None] * (0.6 + 0.6 * v[..., None])
    fibres = (np.sin(np.arange(N)[None, :] * 1.3 + v * 9) > 0.6)
    c[fibres] *= 0.75                                                 # fibres musculaires
    c[v > 0.72] = (186, 162, 132)                                     # os ou gras à nu
    bord = np.zeros((N, N), bool); bord[:4] = bord[-4:] = bord[:, :4] = bord[:, -4:] = True
    c[bord] = c[bord] * 0.4 + np.array([40, 6, 8]) * 0.6               # bords coagulés
    a = np.dstack([np.clip(c, 0, 255).astype(np.uint8), np.full((N, N), 255, np.uint8)])
    return _coulures(a, g + 2, 5, N // 2, (100, 12, 12), (1, 3), (12, 30))


def _coulures(a, g, n, haut=0, col=(92, 10, 10), larg=(1, 3), long_=(14, 50)):
    """Coulures de sang verticales : fines, effilées, avec une goutte au bout et un reflet humide."""
    r = np.random.default_rng(g)
    for _ in range(n):
        x = int(r.integers(0, N))
        l = int(r.integers(*long_))
        w = int(r.integers(*larg))
        y0 = haut + int(r.integers(0, 4))
        for y in range(y0, min(N, y0 + l)):
            k = 1 - (y - y0) / l                                         # s'amincit en descendant
            ww = max(1, round(w * (0.4 + 0.6 * k)))
            x += int(r.choice((0, 0, 0, 0, 1, -1)))                          # léger serpentement
            for dx in range(ww):
                xx = (x + dx) % N
                f = 0.55 + 0.45 * k                                      # plus sombre en haut (coagulé)
                a[y, xx, :3] = np.array(col) * (1.4 - 0.6 * f)
        yb = min(N - 2, y0 + l)                                          # goutte
        for dy in range(2):
            for dx in range(-1, w + 1):
                a[yb + dy, (x + dx) % N, :3] = (120, 14, 12)
        a[min(N - 1, y0 + l // 3), x % N, :3] = (200, 70, 62)              # reflet
    return a


def sang(g=8):
    """Sang : fond coagulé presque noir, flaques fraîches plus vives, caillots, coulures et reflets."""
    v = _bruit(g, ((4, 0.35), (8, 0.35), (32, 0.3)))
    c = np.array([58, 6, 8], float)[None, None] * (0.7 + 0.6 * v[..., None])
    frais = _bruit(g + 3, ((6, 0.6), (16, 0.4))) > 0.58
    c[frais] = c[frais] * 0.35 + np.array([128, 14, 12]) * 0.65         # sang frais
    caillot = _bruit(g + 5, ((12, 0.5), (32, 0.5))) > 0.7
    c[caillot] = (30, 4, 6)                                              # caillots
    a = np.dstack([np.clip(c, 0, 255).astype(np.uint8), np.full((N, N), 255, np.uint8)])
    a = _coulures(a, g + 11, 9, 0, (110, 12, 12))
    r = np.random.default_rng(g + 13)
    h = r.random((N, N)) < 0.025
    a[h & frais, :3] = (214, 96, 86)                                     # reflets humides
    return a


def uni(col, s=0.08, g=1):
    r = np.random.default_rng(g)
    a = np.zeros((16, 16, 4), np.uint8)
    a[..., :3] = np.clip(np.array(col)[None, None] * (1 + s * r.normal(0, 1, (16, 16)))[..., None], 0, 255)
    a[..., 3] = 255
    return a


def generer(bois_png):
    T = {"crane": os_crane(), "peau_cendre": peau(), "peau_tendue": peau_tendue(), "peau_creuse": peau_creuse(),
         "peau_ext": givre(), "peau_avbras": givre(7, 0.28, False), "givre_main": givre(5, 0.7, False), "plaie": plaie(), "sang": sang(),
         "os_sale": os_crane(9), "orbite": uni((12, 9, 9)), "nez": uni((30, 22, 18)), "oeil": uni((232, 34, 22), 0.02),
         "dent": uni((214, 196, 140), 0.1), "griffe": uni((40, 30, 30), 0.15)}
    b = np.array(Image.open(bois_png).convert("RGBA")).astype(float)
    b[..., :3] = b[..., :3] * 0.85 + np.array([205, 225, 238]) * 0.15
    pts = np.random.default_rng(11).random(b.shape[:2]) < 0.06
    b[pts, :3] = (222, 236, 246)
    T["bois_givre"] = np.clip(b, 0, 255).astype(np.uint8)
    # griffes ensanglantées
    g = T["griffe"].astype(float)
    g[8:, :, :3] = g[8:, :, :3] * 0.5 + np.array([90, 14, 12]) * 0.5
    T["griffe"] = g.astype(np.uint8)
    return T


# densité des UV : combien d'unités de texture par pixel du modèle, selon la texture
DENSITE = {"crane": 3.0, "os_sale": 3.0, "peau_cendre": 2.4, "peau_tendue": 3.0, "peau_creuse": 2.2,
           "peau_ext": 2.6, "givre_main": 2.6, "peau_avbras": 2.4, "plaie": 3.0, "sang": 3.0}


def densifier(elements):
    """remplace les UV automatiques par une fenêtre plus grande de la texture (plus de détail par face),
    décalée d'un élément à l'autre pour éviter les répétitions."""
    from render_mc import auto_uv
    for i, e in enumerate(elements):
        f, t = e["from"], e["to"]
        for face, fd in e["faces"].items():
            k = DENSITE.get(fd["texture"][1:])
            if not k:
                continue
            if face in ("north", "south"):
                w, h = t[0] - f[0], t[1] - f[1]
            elif face in ("east", "west"):
                w, h = t[2] - f[2], t[1] - f[1]
            else:
                w, h = t[0] - f[0], t[2] - f[2]
            W, H = min(16, w * k), min(16, h * k)
            r = np.random.default_rng(i * 7 + len(face))
            u0, v0 = r.uniform(0, 16 - W), r.uniform(0, 16 - H)
            if fd["texture"] == "#peau_ext" and face not in ("up", "down"):
                H = 16 * 0.45; v0 = 16 - H                                   # bout du doigt : la partie trempée en bas
            fd["uv"] = [round(u0, 3), round(v0, 3), round(u0 + W, 3), round(v0 + H, 3)]
    return elements
