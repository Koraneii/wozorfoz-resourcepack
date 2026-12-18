"""Couronne impériale détaillée de Wôzorfôz (v2) : modèle + textures.
generer(dossier_assets) écrit models/item/couronne.json et textures/item/couronne/*.png."""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

NS = "wozorfoz"
rng = np.random.default_rng(1212)


# ------------------------------------------------------------------ textures
def _bruit(h, w, s=1.0):
    return rng.normal(0, s, (h, w))


def tex_or(w=32, h=32, base=(226, 176, 52), clair=(255, 232, 140), sombre=(150, 100, 22)):
    y, x = np.mgrid[0:h, 0:w] / max(h, w)
    g = 0.55 + 0.35 * np.sin((x * 1.3 + y * 0.7) * 5.0) + 0.06 * _bruit(h, w)
    g = np.clip(g, 0, 1)[..., None]
    b, c, s = (np.array(v, float) for v in (base, clair, sombre))
    col = np.where(g > 0.5, b + (c - b) * (g - 0.5) * 2, s + (b - s) * g * 2)
    return np.clip(col, 0, 255).astype(np.uint8)


def frise_or(w=128, h=32):
    """Bandeau ciselé : perlé en haut et en bas, rinceaux au centre."""
    col = tex_or(w, h).astype(float)
    im = Image.fromarray(col.astype(np.uint8))
    d = ImageDraw.Draw(im)
    fonce, clair = (120, 78, 16), (255, 236, 160)
    # filets
    for yy in (4, h - 5):
        d.line([(0, yy), (w, yy)], fill=fonce, width=1)
    # perlé
    for yy in (1, h - 3):
        for xx in range(1, w, 4):
            d.ellipse([xx, yy, xx + 2, yy + 2], fill=clair, outline=fonce)
    # rinceaux (vague + volutes)
    pts = [(x, h / 2 + 5 * math.sin(x / w * 2 * math.pi * 4)) for x in range(w)]
    d.line(pts, fill=fonce, width=2)
    d.line([(x, y - 1) for x, y in pts], fill=clair, width=1)
    for k in range(8):
        cx = (k + 0.5) * w / 8
        cy = h / 2 - 5 * math.sin((k + 0.5) / 8 * 2 * math.pi * 4)
        r = 3
        d.arc([cx - r, cy - r, cx + r, cy + r], 0, 300, fill=fonce, width=1)
        d.point((cx, cy), fill=clair)
    return np.array(im)


def hermine(w=128, h=32):
    y, x = np.mgrid[0:h, 0:w]
    base = 228 + _bruit(h, w, 7) + 10 * np.sin(x * 1.7 + y * 0.4)
    base -= 22 * (y / h) ** 2  # rouleau : plus sombre vers le bas
    poil = np.clip(base[..., None] * np.array([1.0, 0.985, 0.95]), 0, 255)
    im = Image.fromarray(poil.astype(np.uint8))
    d = ImageDraw.Draw(im)
    for i, xx in enumerate(range(8, w, 16)):
        yy = 10 if i % 2 == 0 else 22
        d.polygon([(xx, yy - 4), (xx + 1.6, yy + 2), (xx, yy + 5), (xx - 1.6, yy + 2)], fill=(20, 17, 17))
        d.line([(xx - 2, yy - 5), (xx, yy - 3), (xx + 2, yy - 5)], fill=(40, 34, 34))
    return np.array(im)


def velours(n=32):
    y, x = np.mgrid[0:n, 0:n]
    pli = 0.86 + 0.1 * np.sin(x / n * 2 * math.pi * 2) + 0.06 * _bruit(n, n)
    c = np.array([140, 14, 26], float) * pli[..., None]
    c[..., 0] += 18 * (pli > 0.95)
    return np.clip(c, 0, 255).astype(np.uint8)


def gemme(col, n=16):
    col = np.array(col, float)
    im = np.zeros((n, n, 3))
    y, x = np.mgrid[0:n, 0:n] + 0.5
    cx = cy = n / 2
    # facettes : 8 secteurs alternés + table centrale
    ang = np.arctan2(y - cy, x - cx)
    sect = ((ang + math.pi) / (2 * math.pi) * 8).astype(int) % 2
    r = np.maximum(abs(x - cx), abs(y - cy)) / (n / 2)
    f = np.where(sect == 0, 0.7, 0.95)
    f = np.where(r < 0.45, 1.15, f)
    f = np.where(r > 0.86, 0.5, f)
    im = col * f[..., None]
    # reflet
    hl = np.exp(-((x - n * 0.34) ** 2 + (y - n * 0.3) ** 2) / (n * 0.12) ** 2)
    im = im + (255 - im) * hl[..., None] * 0.85
    return np.clip(im, 0, 255).astype(np.uint8)


def perle(n=16):
    y, x = np.mgrid[0:n, 0:n] + 0.5
    r = np.hypot(x - n / 2, y - n / 2) / (n / 2)
    base = np.array([238, 232, 222], float) * (1 - 0.28 * r ** 2)[..., None]
    base[..., 0] += 10 * r
    base[..., 2] += 8 * (1 - r)
    hl = np.exp(-((x - n * 0.36) ** 2 + (y - n * 0.32) ** 2) / (n * 0.14) ** 2)
    base = base + (255 - base) * hl[..., None]
    return np.clip(base, 0, 255).astype(np.uint8)


def _forme(n, ss, dessin):
    N = n * ss
    im = Image.new("L", (N, N), 0)
    dessin(ImageDraw.Draw(im), N / 2)
    m = np.array(im.resize((n, n), Image.LANCZOS)) > 110
    return m


def _joyau(mask, col, brillance=0.9, reflet=(0.36, 0.3), sombre=1.0):
    """Remplit une forme comme une pierre polie : biseau éclairé en haut à gauche, reflet."""
    import cv2
    n = mask.shape[0]
    dist = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 3)
    bev = np.clip(dist / (n * 0.05), 0, 1)
    gy, gx = np.gradient(cv2.GaussianBlur(dist, (0, 0), 1.0))
    lum = -(gx * -0.7 + gy * -0.7)  # lumière venant du haut-gauche
    f = 0.78 + 0.32 * np.clip(lum, -1, 1) * (1 - bev) + 0.12 * bev
    y, x = np.mgrid[0:n, 0:n] / n
    f += 0.1 * (0.5 - y)
    c = np.array(col, float)[None, None, :] * f[..., None] * sombre
    hl = np.exp(-((x - reflet[0]) ** 2 + (y - reflet[1]) ** 2) / 0.006) * brillance
    c = c + (255 - c) * hl[..., None] * (sombre >= 1)
    out = np.zeros((n, n, 4), np.uint8)
    out[..., :3] = np.clip(c, 0, 255)
    out[..., 3] = mask * 255
    return out


BRUN_G, ORANGE_G = (82, 40, 16), (255, 146, 34)


def _engrenage(d, c):
    rt, rb = 0.74, 0.58
    for k in range(8):
        a = k * math.pi / 4
        w1, w2 = 0.2, 0.15
        d.polygon([(c + rb * c * math.cos(a - w1), c + rb * c * math.sin(a - w1)),
                   (c + rt * c * math.cos(a - w2), c + rt * c * math.sin(a - w2)),
                   (c + rt * c * math.cos(a + w2), c + rt * c * math.sin(a + w2)),
                   (c + rb * c * math.cos(a + w1), c + rb * c * math.sin(a + w1))], fill=255)
    d.ellipse([c - 0.6 * c, c - 0.6 * c, c + 0.6 * c, c + 0.6 * c], fill=255)
    d.ellipse([c - 0.43 * c, c - 0.43 * c, c + 0.43 * c, c + 0.43 * c], fill=0)


def _anneau(d, c):
    d.ellipse([c - 0.43 * c, c - 0.43 * c, c + 0.43 * c, c + 0.43 * c], fill=255)
    d.ellipse([c - 0.29 * c, c - 0.29 * c, c + 0.29 * c, c + 0.29 * c], fill=0)


def _moyeu(d, c):
    d.ellipse([c - 0.29 * c, c - 0.29 * c, c + 0.29 * c, c + 0.29 * c], fill=255)


def textures_embleme(n=64, ss=4):
    """Couches de l'emblème incrusté : fond (or + émail orange), engrenage, anneau, moyeu."""
    def fond(d, c):
        d.ellipse([0, 0, 2 * c, 2 * c], fill=255)
    m_fond = _forme(n, ss, fond)
    y, x = np.mgrid[0:n, 0:n] + 0.5
    r = np.hypot(x - n / 2, y - n / 2) / (n / 2)
    base = _joyau(m_fond, (226, 178, 60), brillance=0.0)
    email = _joyau(m_fond, (255, 150, 40), brillance=0.0)
    guill = 0.95 + 0.06 * np.sin(r * 60)  # guilloché sous l'émail
    email[..., :3] = np.clip(email[..., :3] * guill[..., None], 0, 255)
    base[r < 0.84] = email[r < 0.84]
    base[(r > 0.84) & (r < 0.87)] = (120, 80, 16, 255)
    t = {"emb_fond": base}
    for nom, dessin, col in (("emb_engrenage", _engrenage, BRUN_G), ("emb_anneau", _anneau, ORANGE_G),
                             ("emb_moyeu", _moyeu, BRUN_G)):
        m = _forme(n, ss, dessin)
        t[nom] = _joyau(m, col, brillance=0.75 if nom != "emb_engrenage" else 0.45,
                        reflet=(0.42, 0.38) if nom == "emb_moyeu" else (0.36, 0.3))
        t[nom + "_flanc"] = _joyau(m, col, brillance=0, sombre=0.55)
    return t


TEXTURES = {}


def _textures():
    TEXTURES.update({
        "or_fin": tex_or(32, 32),
        "or_sombre": tex_or(32, 32, base=(186, 136, 36), clair=(232, 190, 90), sombre=(110, 72, 14)),
        "frise": frise_or(),
        "hermine": hermine(),
        "velours": velours(),
        "rubis": gemme((200, 18, 40)),
        "saphir": gemme((30, 60, 190)),
        "emeraude": gemme((20, 150, 70)),
        "perle": perle(),
        **textures_embleme(),
    })


# ------------------------------------------------------------------ géométrie
EL = []
FACES = ("north", "south", "east", "west", "up", "down")


def _ramene(a0, a1):
    """Ramène un intervalle d'UV dans 0..16 (sinon le jeu lit les textures voisines de l'atlas)."""
    span = a1 - a0
    if span > 16:
        return 0.0, 16.0
    a0 = a0 % 16
    if a0 + span > 16:
        a0 = 16 - span
    return round(a0, 3), round(a0 + span, 3)


def _uv_auto(f, t, face):
    x0, y0, z0 = f
    x1, y1, z1 = t
    if face in ("north", "south"):
        u, v = (x0, x1), (16 - y1, 16 - y0)
    elif face in ("east", "west"):
        u, v = (z0, z1), (16 - y1, 16 - y0)
    else:
        u, v = (x0, x1), (z0, z1)
    u0, u1 = _ramene(*u)
    v0, v1 = _ramene(*v)
    return [u0, v0, u1, v1]


def box(f, t, tex, rot=None, uvs=None, faces=FACES):
    fs = {}
    for k in faces:
        d = {"texture": "#" + tex}
        if uvs and k in uvs:
            d = {"texture": "#" + uvs[k][0], "uv": uvs[k][1]}
        elif tex in ("rubis", "saphir", "emeraude", "perle") or tex.startswith("emb_"):
            d["uv"] = [0, 0, 16, 16]
        else:
            d["uv"] = _uv_auto(f, t, k)
        fs[k] = d
    e = {"from": [round(v, 3) for v in f], "to": [round(v, 3) for v in t], "faces": fs}
    if rot:
        e["rotation"] = rot
    EL.append(e)
    return e


def cube(c, s, tex, rot=None):
    h = s / 2
    return box([c[0] - h, c[1] - h, c[2] - h], [c[0] + h, c[1] + h, c[2] + h], tex, rot)


def _rotv(v, axis, ang):
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    x, y, z = v
    if axis == "x":
        return (x, y * c - z * s, y * s + z * c)
    if axis == "y":
        return (x * c + z * s, y, -x * s + z * c)
    return (x * c - y * s, x * s + y * c, z)


def barre(p0, p1, larg, ep, axis, tex="or_fin"):
    """Barre droite de p0 à p1 dans le plan perpendiculaire à `axis` (x ou z),
    angles quantifiés à 22,5°. larg = dimension le long de `axis`, ep = épaisseur."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    m = (p0 + p1) / 2
    d = p1 - p0
    L = float(np.linalg.norm(d))
    u = d / L
    best = None
    for base in ("v", "h"):
        for ang in (-45, -22.5, 0, 22.5, 45):
            if base == "v":
                v0 = (0, 1, 0)
            else:
                v0 = (0, 0, 1) if axis == "x" else (1, 0, 0)
            w = _rotv(v0, axis, ang)
            sc = abs(float(np.dot(w, u)))
            if best is None or sc > best[0] + 1e-6:
                best = (sc, base, ang)
    _, base, ang = best
    h = [0, 0, 0]
    if axis == "x":
        h[0] = larg / 2
        if base == "v":
            h[1], h[2] = L / 2, ep / 2
        else:
            h[1], h[2] = ep / 2, L / 2
    else:
        h[2] = larg / 2
        if base == "v":
            h[1], h[0] = L / 2, ep / 2
        else:
            h[1], h[0] = ep / 2, L / 2
    rot = {"angle": ang, "axis": axis, "origin": [round(v, 3) for v in m]} if ang else None
    return box(m - h, m + h, tex, rot)


def _construire():
    EL.clear()
    # --- bordure d'hermine
    Ya, Yb, a0, a1, ep = 11.0, 12.9, 0.3, 15.7, 1.1
    hm = ("hermine", [0, 0, 16, 16])
    hb = ("hermine", [0, 0, 16, 4])
    box([a0, Ya, a0], [a1, Yb, a0 + ep], "hermine", uvs={k: hm for k in ("north", "south")} | {k: hb for k in ("up", "down", "east", "west")})
    box([a0, Ya, a1 - ep], [a1, Yb, a1], "hermine", uvs={k: hm for k in ("north", "south")} | {k: hb for k in ("up", "down", "east", "west")})
    box([a0, Ya, a0 + ep], [a0 + ep, Yb, a1 - ep], "hermine", uvs={k: hm for k in ("east", "west")} | {k: hb for k in ("up", "down", "north", "south")})
    box([a1 - ep, Ya, a0 + ep], [a1, Yb, a1 - ep], "hermine", uvs={k: hm for k in ("east", "west")} | {k: hb for k in ("up", "down", "north", "south")})

    # --- bandeau d'or ciselé
    Y0, Y1, b0, b1, e = 12.9, 16.2, 0.8, 15.2, 1.0
    fr = ("frise", [0, 0, 16, 16])
    so = ("or_sombre", [0, 0, 16, 16])
    box([b0, Y0, b0], [b1, Y1, b0 + e], "or_sombre", uvs={"north": fr})
    box([b0, Y0, b1 - e], [b1, Y1, b1], "or_sombre", uvs={"south": fr})
    box([b0, Y0, b0 + e], [b0 + e, Y1, b1 - e], "or_sombre", uvs={"west": fr})
    box([b1 - e, Y0, b0 + e], [b1, Y1, b1 - e], "or_sombre", uvs={"east": fr})
    # filet d'or en crête
    t0, t1 = b0 - 0.15, b1 + 0.15
    box([t0, Y1, t0], [t1, Y1 + 0.35, t0 + 1.2], "or_fin")
    box([t0, Y1, t1 - 1.2], [t1, Y1 + 0.35, t1], "or_fin")
    box([t0, Y1, t0 + 1.2], [t0 + 1.2, Y1 + 0.35, t1 - 1.2], "or_fin")
    box([t1 - 1.2, Y1, t0 + 1.2], [t1, Y1 + 0.35, t1 - 1.2], "or_fin")
    Yc = Y1 + 0.35

    # --- pierres du bandeau, sur les 4 faces
    ym = (Y0 + Y1) / 2
    cotes = ["n", "s", "w", "e"]
    alt = {"n": ("saphir", "emeraude"), "s": ("emeraude", "saphir"), "w": ("saphir", "saphir"),
           "e": ("emeraude", "emeraude")}

    def sur_face(cote, t, prof):
        """point à la position t (0..16 le long de la face) et à `prof` vers l'extérieur."""
        if cote == "n":
            return (t, b0 - prof)
        if cote == "s":
            return (16 - t, b1 + prof)
        if cote == "w":
            return (b0 - prof, 16 - t)
        return (b1 + prof, t)

    def joyau(cote, t, lw, lh, tex, saillie=0.45, chaton=0.3):
        """chaton d'or + pierre en saillie sur la face extérieure."""
        for (w, h, s, tx) in [(lw + chaton * 2, lh + chaton * 2, saillie * 0.55, "or_fin"),
                              (lw, lh, saillie, tex)]:
            a, c = sur_face(cote, t - w / 2, 0), sur_face(cote, t + w / 2, s)
            lo = [min(a[0], c[0]), ym - h / 2, min(a[1], c[1])]
            hi = [max(a[0], c[0]), ym + h / 2, max(a[1], c[1])]
            if cote in "ns":
                lo[2], hi[2] = (b0 - s, b0 + 0.05) if cote == "n" else (b1 - 0.05, b1 + s)
            else:
                lo[0], hi[0] = (b0 - s, b0 + 0.05) if cote == "w" else (b1 - 0.05, b1 + s)
            box(lo, hi, tx)

    for cote in cotes:
        g1, g2 = alt[cote]
        if cote != "n":
            joyau(cote, 8, 1.8, 2.0, "rubis", saillie=0.6)
        joyau(cote, 4.9, 1.1, 1.3, g1)
        joyau(cote, 11.1, 1.1, 1.3, g2)
        for t in (2.7, 6.6, 9.4, 13.3):
            if cote == "n" and t in (6.6, 9.4):
                continue  # place du médaillon
            x, z = sur_face(cote, t, 0.25)
            cube((x, ym, z), 0.6, "perle")

    # --- médaillon de l'Empire à l'avant : disque d'or (octogone) + plaque peinte de l'emblème
    z = b0
    R = 1.55
    box([8 - R, ym - R, z - 0.32], [8 + R, ym + R, z + 0.05], "or_sombre")
    box([8 - R, ym - R, z - 0.3], [8 + R, ym + R, z + 0.03], "or_sombre",
        {"angle": 45, "axis": "z", "origin": [8, ym, z - 0.13]})
    D = 1.62
    def plan(zf, tex):
        box([8 - D, ym - D, zf], [8 + D, ym + D, zf], tex, faces=("north",))
    plan(z - 0.34, "emb_fond")
    # couches en relief : flancs empilés puis face polie
    for (z0, z1, nom) in ((0.34, 0.52, "emb_engrenage"), (0.52, 0.68, "emb_anneau"), (0.68, 0.86, "emb_moyeu")):
        k = 4
        for i in range(k):
            plan(z - (z0 + (z1 - z0) * i / k), nom + "_flanc")
        plan(z - z1, nom)
    # --- fleurs de lys au milieu des côtés (axes N, S, E, O)
    def lys(cote):
        # construit dans le plan de la face, épaisseur 0.7 vers l'intérieur du bandeau
        axis = "z" if cote in "ns" else "x"
        zf = {"n": b0 + 0.15, "s": b1 - 0.85, "w": b0 + 0.15, "e": b1 - 0.85}[cote]

        def B(x0, y0, x1, y1, tex="or_fin", ang=0, org=None, ep=0.7, dz=0):
            if axis == "z":
                lo, hi = [x0, y0, zf + dz], [x1, y1, zf + dz + ep]
                o = [org[0], org[1], zf + dz + ep / 2] if org else None
            else:
                lo, hi = [zf + dz, y0, 16 - x1], [zf + dz + ep, y1, 16 - x0]
                o = [zf + dz + ep / 2, org[1], 16 - org[0]] if org else None
                ang = -ang
            r = {"angle": ang, "axis": axis, "origin": o} if ang else None
            if cote in "se":  # vu de derrière : miroir
                if axis == "z":
                    lo[0], hi[0] = 16 - hi[0], 16 - lo[0]
                    if r:
                        r["origin"][0] = 16 - r["origin"][0]; r["angle"] = -r["angle"]
                else:
                    lo[2], hi[2] = 16 - hi[2], 16 - lo[2]
                    if r:
                        r["origin"][2] = 16 - r["origin"][2]; r["angle"] = -r["angle"]
            return box(lo, hi, tex, r)

        y = Yc
        B(7.45, y, 8.55, y + 3.0)                                  # pétale central
        B(7.55, y + 2.55, 8.45, y + 3.45, ang=45, org=(8, y + 3.0))  # pointe
        B(6.5, y + 0.9, 9.5, y + 1.5, "or_sombre", dz=-0.15, ep=1.0)  # ligature
        for sgn in (-1, 1):
            cx = 8 + sgn * 1.25
            B(cx - 0.35, y + 0.9, cx + 0.35, y + 2.6, ang=-sgn * 22.5, org=(cx, y + 1.6))
            cx2 = 8 + sgn * 1.85
            B(cx2 - 0.3, y + 2.1, cx2 + 0.3, y + 2.9, ang=-sgn * 45, org=(cx2, y + 2.4))
            B(8 + sgn * 0.75 - 0.25, y - 0.1, 8 + sgn * 0.75 + 0.25, y + 0.9)  # pied
        # rubis au cœur de la ligature
        B(7.6, y + 0.85, 8.4, y + 1.55, "rubis", dz=-0.35, ep=0.4)

    for c in cotes:
        lys(c)

    # --- croix pattées aux coins (tournées à 45° vers l'extérieur)
    def croix(cx, cz, sens):
        y = Yc
        o = [cx, y + 2, cz]
        r = {"angle": 45 * sens, "axis": "y", "origin": o}
        def B(x0, y0, x1, y1, tex="or_fin", ep=0.6, dz=0):
            return box([cx + x0, y0, cz - ep / 2 + dz], [cx + x1, y1, cz + ep / 2 + dz], tex, dict(r, origin=list(o)))
        B(-0.45, y, 0.45, y + 3.2)                   # fût
        B(-0.8, y + 2.7, 0.8, y + 3.4)               # empattement haut
        B(-1.5, y + 1.55, 1.5, y + 2.25)             # bras
        B(-1.7, y + 1.3, -1.3, y + 2.5)              # empattements latéraux
        B(1.3, y + 1.3, 1.7, y + 2.5)
        B(-0.4, y + 1.5, 0.4, y + 2.3, "emeraude", ep=0.9)  # pierre au centre

    k = 1.05
    croix(b0 + k, b0 + k, -1)
    croix(b1 - k, b1 - k, -1)
    croix(b1 - k, b0 + k, 1)
    croix(b0 + k, b1 - k, 1)

    # --- perles sur pointes entre lys et croix
    for t in (4.3, 11.7):
        for c in cotes:
            x, zz = sur_face(c, t, -0.5)
            box([x - 0.15, Yc, zz - 0.15], [x + 0.15, Yc + 0.9, zz + 0.15], "or_fin")
            cube((x, Yc + 1.15, zz), 0.65, "perle")

    # --- calotte de velours
    box([1.9, 13.2, 1.9], [14.1, 16.6, 14.1], "velours")
    yb, ytop, R = 16.6, 22.0, 6.1
    n = 9
    for i in range(n):
        y0 = yb + (ytop - yb) * i / n
        y1 = yb + (ytop - yb) * (i + 1) / n
        r = R * math.sqrt(max(0.0, 1 - ((y0 + y1) / 2 - yb) ** 2 / (ytop - yb + 0.3) ** 2))
        box([8 - r, y0, 8 - r], [8 + r, y1, 8 + r], "velours")

    # --- arceaux (4 demi-arcs partant de derrière les lys vers le sommet)
    prof = [(1.75, Yc + 1.2), (1.75, Yc + 3.2), (2.35, Yc + 4.65), (3.75, Yc + 6.05),
            (5.6, Yc + 6.8), (7.4, Yc + 6.8)]
    top_y = Yc + 6.8
    for c in cotes:
        pts = []
        for (d, yy) in prof:
            if c == "n":
                pts.append((8, yy, d))
            elif c == "s":
                pts.append((8, yy, 16 - d))
            elif c == "w":
                pts.append((d, yy, 8))
            else:
                pts.append((16 - d, yy, 8))
        axis = "x" if c in "ns" else "z"
        for p0, p1 in zip(pts, pts[1:]):
            barre(p0, p1, 1.1, 0.75, axis)
        # perles sur l'arceau
        for i in range(1, len(pts) - 1):
            p = np.array(pts[i], float)
            out = np.array([0, 0.55, 0], float)
            if c == "n":
                out += [0, 0, -0.45]
            elif c == "s":
                out += [0, 0, 0.45]
            elif c == "w":
                out += [-0.45, 0, 0]
            else:
                out += [0.45, 0, 0]
            cube(tuple(p + out * (1 if i < 3 else 0.7)), 0.55, "perle")

    # --- croisée et monde crucifère
    box([7.0, top_y - 0.5, 7.0], [9.0, top_y + 0.45, 9.0], "or_sombre")
    oy = top_y + 1.85
    box([6.85, oy - 1.15, 6.85], [9.15, oy + 1.15, 9.15], "or_fin")
    box([7.05, oy - 1.3, 7.05], [8.95, oy + 1.3, 8.95], "or_fin")
    box([6.85, oy - 1.15, 6.85], [9.15, oy + 1.15, 9.15], "or_fin",
        {"angle": 45, "axis": "y", "origin": [8, oy, 8]})
    box([6.7, oy - 0.25, 6.7], [9.3, oy + 0.25, 9.3], "or_sombre")      # équateur
    box([7.75, oy - 1.25, 6.7], [8.25, oy + 1.25, 9.3], "or_sombre")    # méridien
    cy = oy + 1.3
    box([7.65, cy, 7.65], [8.35, cy + 2.6, 8.35], "or_fin")
    box([6.8, cy + 1.45, 7.65], [9.2, cy + 2.05, 8.35], "or_fin")
    box([7.55, cy + 1.4, 7.45], [8.45, cy + 2.1, 8.55], "rubis")


def modele():
    _construire()
    tx = {k: f"{NS}:item/couronne/{k}" for k in TEXTURES}
    tx["particle"] = f"{NS}:item/couronne/or_fin"
    return {
        "credit": "Empire Consulaire de Wozorfoz",
        "textures": tx,
        "elements": list(EL),
        "display": {
            "head": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
            "gui": {"rotation": [25, 45, 0], "translation": [0, -8, 0], "scale": [0.62, 0.62, 0.62]},
            "ground": {"translation": [0, -5, 0], "scale": [0.5, 0.5, 0.5]},
            "fixed": {"translation": [0, -8, 0], "scale": [0.62, 0.62, 0.62]},
            "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, -2, 1], "scale": [0.4, 0.4, 0.4]},
            "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, -3, 0], "scale": [0.4, 0.4, 0.4]},
        },
    }


def generer(assets):
    """assets = .../assets/wozorfoz"""
    _textures()
    os.makedirs(f"{assets}/textures/item/couronne", exist_ok=True)
    for k, a in TEXTURES.items():
        Image.fromarray(a).convert("RGBA").save(f"{assets}/textures/item/couronne/{k}.png")
    m = modele()
    with open(f"{assets}/models/item/couronne.json", "w", encoding="utf-8") as fh:
        json.dump(m, fh, indent=1, ensure_ascii=False)
    return m


if __name__ == "__main__":
    _textures()
    print(len(modele()["elements"]))
