"""Autel de Tinitro et porte scellée du Sanctuaire du Réceptacle (coordonnées réelles : 16 = 1 bloc)."""
import math, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import modeles_couronne as mc

NS = "wozorfoz"
rng = np.random.default_rng(1427)
T = {}


# ------------------------------------------------------------------ textures
def pierre_veinee(n=64, graine=3):
    r = np.random.default_rng(graine)
    y, x = np.mgrid[0:n, 0:n]
    v = 52 + 10 * r.normal(0, 1, (n, n))
    v += 8 * np.sin(x / 5 + r.normal(0, 0.3, (n, n))) * np.sin(y / 9)
    # joints de pierre
    joint = ((y % 21) < 1) | (((x + (y // 21) * 13) % 29) < 1)
    v = np.where(joint, v * 0.55, v)
    c = np.stack([v * 0.95, v * 0.93, v * 1.0], -1)
    im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(im)
    # veines rouges : marches aléatoires, comme de la chair qui aurait coulé dans la roche
    for _ in range(5):
        px, py = r.uniform(0, n), r.uniform(0, n * 0.4)
        a = r.uniform(1.2, 1.9)
        pts = [(px, py)]
        for _ in range(26):
            a += r.normal(0, 0.45)
            px += math.cos(a) * 2.4
            py += abs(math.sin(a)) * 2.4
            pts.append((px, py))
        d.line(pts, fill=(96, 10, 12), width=2)
        d.line(pts, fill=(150, 22, 20), width=1)
    return np.array(im.convert("RGBA"))


def uni(col, n=16, bruit=6, g=1):
    r = np.random.default_rng(g)
    c = np.array(col, float)[None, None, :] + r.normal(0, bruit, (n, n, 1))
    out = np.zeros((n, n, 4), np.uint8)
    out[..., :3] = np.clip(c, 0, 255)
    out[..., 3] = 255
    return out


def chaine(n=32):
    """maillons vus de côté, le long de l'axe horizontal (u)."""
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k in range(4):
        x0 = k * 8 - 2
        if k % 2 == 0:
            d.ellipse([x0, 6, x0 + 12, 26], outline=(92, 88, 92, 255), width=3)
            d.ellipse([x0 + 1, 7, x0 + 11, 25], outline=(40, 38, 42, 255), width=1)
        else:
            d.rectangle([x0 + 1, 14, x0 + 11, 18], fill=(70, 66, 70, 255))
    return np.array(im)


def cire(n=16):
    a = uni((22, 18, 20), n, 4, 7)
    a[:, 3:5, :3] = np.clip(a[:, 3:5, :3].astype(int) + 22, 0, 255)
    return a


def textures(dossier_pack):
    T["pierre"] = pierre_veinee()
    T["pierre_p"] = pierre_veinee(64, 9)
    v = pierre_veinee(64, 21).astype(float)
    v[..., :3] *= 0.7
    T["vantail"] = v.astype(np.uint8)
    T["cire"] = cire()
    T["chaine"] = chaine()
    T["sang"] = uni((92, 8, 10), 16, 10, 3)
    T["chaine_f"] = uni((46, 44, 48), 16, 5, 5)
    base = f"{dossier_pack}/textures/item"
    for nom, chemin in (("os", "nature/wendigo_os_sale"), ("crane", "nature/wendigo_crane"),
                        ("flamme", "reception/flamme_torchere"), ("sceau_sang", "nature/sceau_sang_1"),
                        ("sceau_encre", "nature/sceau_encre_1_4")):
        im = Image.open(f"{base}/{chemin}.png").convert("RGBA")
        w, h = im.size
        if h > w:  # texture animée : première image pour l'aperçu
            im = im.crop((0, 0, w, w))
        T[nom] = np.array(im)


CHEMINS = {"pierre": "sanctuaire/pierre", "pierre_p": "sanctuaire/pierre_p", "vantail": "sanctuaire/vantail", "cire": "sanctuaire/cire",
           "chaine": "sanctuaire/chaine", "chaine_f": "sanctuaire/chaine_f", "sang": "sanctuaire/sang", "os": "nature/wendigo_os_sale",
           "crane": "nature/wendigo_crane", "flamme": "reception/flamme_torchere",
           "sceau_sang": "nature/sceau_sang_1", "sceau_encre": "nature/sceau_encre_1_4"}
PLEIN = ("sceau_sang", "sceau_encre", "flamme", "chaine", "crane")


def B(f, t, tex, rot=None, faces=mc.FACES):
    e = mc.box(f, t, tex, rot, faces=faces)
    if tex in PLEIN:
        for fd in e["faces"].values():
            fd["uv"] = [0, 0, 16, 16]
    return e


def plan_xy(cx, cy, z, taille, tex, face="north"):
    h = taille / 2
    return B([cx - h, cy - h, z], [cx + h, cy + h, z], tex, faces=(face,))


def plan_xz(cx, cz, y, taille, tex):
    h = taille / 2
    return B([cx - h, y, cz - h], [cx + h, y, cz + h], tex, faces=("up",))


def bougie(x, z, y, h, flamme=True):
    B([x - 0.7, y, z - 0.7], [x + 0.7, y + h, z + 0.7], "cire")
    B([x - 1.0, y, z - 1.0], [x + 1.0, y + 0.4, z + 1.0], "cire")           # flaque de cire
    B([x + 0.55, y + h * 0.4, z - 0.25], [x + 0.85, y + h - 0.2, z + 0.05], "cire")  # coulure
    B([x - 0.08, y + h, z - 0.08], [x + 0.08, y + h + 0.5, z + 0.08], "cire")  # mèche
    if flamme:
        for ang in (45, -45):
            B([x - 0.75, y + h + 0.3, z], [x + 0.75, y + h + 2.6, z], "flamme",
              {"angle": ang, "axis": "y", "origin": [x, y + h, z]}, faces=("north", "south"))


def crane(x, y, z, encastre=False):
    """petit crâne humain, face vers le nord (−z)."""
    B([x - 2.1, y + 1.2, z - 2.0], [x + 2.1, y + 4.4, z + 2.2], "os")        # boîte crânienne
    B([x - 1.6, y, z - 2.2], [x + 1.6, y + 1.4, z + 0.6], "os")              # mâchoire
    for dx in (-0.95, 0.95):                                                 # orbites
        B([x + dx - 0.6, y + 1.9, z - 2.12], [x + dx + 0.6, y + 2.9, z - 2.02], "cire", faces=("north",))
    B([x - 0.3, y + 1.3, z - 2.32], [x + 0.3, y + 1.8, z - 2.22], "cire", faces=("north",))   # nez
    B([x - 1.3, y + 0.3, z - 2.32], [x + 1.3, y + 0.55, z - 2.22], "cire", faces=("north",))  # dents


def pique_os(x, y, z, axe, ang, l=6, e=1.1):
    """pointe d'os qui sort de la pierre, inclinée."""
    if axe == "z":
        B([x - e / 2, y, z - e / 2], [x + e / 2, y + l, z + e / 2], "os", {"angle": ang, "axis": "z", "origin": [x, y, z]})
    else:
        B([x - e / 2, y, z - e / 2], [x + e / 2, y + l, z + e / 2], "os", {"angle": ang, "axis": "x", "origin": [x, y, z]})


# ------------------------------------------------------------------ autel (2 blocs de large)
def autel(flammes=True):
    mc.EL.clear()
    B([-1, 0, -1], [33, 3, 17], "pierre")
    B([1, 3, 1], [31, 13, 15], "pierre_p")
    B([-0.5, 13, -0.5], [32.5, 16, 16.5], "pierre")
    plan_xy(16, 8, 0.95, 11, "sceau_sang")                  # sceau tracé au sang sur la face
    plan_xz(16, 8, 16.02, 12, "sceau_sang")                  # et sur la table, là où l'on verse
    for (x, l) in ((5, 4.5), (9.5, 2.5), (14, 6), (21, 3.5), (27.5, 5)):   # coulures sur le chant
        B([x, 13 - l, -0.65], [x + 0.9, 13.2, -0.45], "sang")
    for (x, z, h) in ((2.5, 2.5, 7), (29.5, 2.5, 5.5), (3, 13, 4.5), (29, 13.5, 8), (24, 13, 3.5), (7, 13.5, 6)):
        bougie(x, z, 16, h, flammes)
    # offrande : crâne et deux os croisés
    crane(16, 16, 11.5)
    B([13, 16, 6], [19, 16.9, 7], "os", {"angle": 22.5, "axis": "y", "origin": [16, 16.4, 6.5]})
    B([13, 16, 6], [19, 16.9, 7], "os", {"angle": -22.5, "axis": "y", "origin": [16, 16.4, 6.5]})
    # pointes d'os qui percent la pierre
    pique_os(-0.5, 10, 4, "z", 22.5)
    pique_os(-0.5, 6, 12, "z", 45, 5)
    pique_os(32.5, 9, 6, "z", -22.5)
    pique_os(32.5, 5, 13, "z", -45, 5)
    pique_os(8, 9, -0.5, "x", -22.5, 5)
    pique_os(25, 7, -0.5, "x", -45, 4)
    return list(mc.EL)


# ------------------------------------------------------------------ porte scellée (3 blocs × 4 blocs)
def porte():
    mc.EL.clear()
    # piliers et linteau
    B([0, 0, 0], [8, 54, 16], "pierre")
    B([40, 0, 0], [48, 54, 16], "pierre")
    B([-1, 0, -1], [9, 4, 17], "pierre_p")
    B([39, 0, -1], [49, 4, 17], "pierre_p")
    B([-2, 50, -1], [50, 58, 17], "pierre")
    for (x0, x1, y0, y1) in ((4, 44, 58, 61), (10, 38, 61, 63.5), (18, 30, 63.5, 64)):   # fronton en gradins
        B([x0, y0, 0], [x1, y1, 16], "pierre_p")
    # vantaux, en retrait
    B([8, 0, 6], [24, 50, 10], "vantail")
    B([24, 0, 6], [40, 50, 10], "vantail")
    B([23.6, 0, 5.6], [24.4, 50, 10], "sang")                 # jointure scellée de sang séché
    # chaînes en croix
    for (ang, z) in ((45, 5.2), (-45, 4.7)):
        B([3, 25.6, z - 0.15], [45, 28.9, z + 0.15], "chaine", {"angle": ang, "axis": "z", "origin": [24, 27.25, z]},
          faces=("north", "south"))
    for (x, y) in ((9.2, 12.4), (38.8, 12.4), (9.2, 42.1), (38.8, 42.1)):     # crampons
        B([x - 1, y - 1, 4.2], [x + 1, y + 1, 6], "chaine_f")
    # le sceau, au centre : disque de pierre et encre de l'ombre
    B([16, 19, 3.6], [32, 35, 6], "pierre")
    B([17.5, 17.5, 3.8], [30.5, 36.5, 6], "pierre")
    B([14.5, 20.5, 3.8], [33.5, 33.5, 6], "pierre")
    plan_xy(24, 27, 3.5, 15, "sceau_encre")
    for (x, l) in ((19, 6), (22.5, 10), (27, 7.5), (30, 4)):  # coulures sous le sceau
        B([x, 19 - l, 5.7], [x + 0.9, 19.3, 5.95], "sang")
    # os qui percent les piliers et le linteau
    for (x, y, ang, l) in ((0, 14, 45, 7), (0, 30, 22.5, 6), (0, 44, 45, 5)):
        pique_os(x, y, 8, "z", ang, l)
    for (x, y, ang, l) in ((48, 18, -45, 7), (48, 34, -22.5, 6), (48, 46, -45, 5)):
        pique_os(x, y, 8, "z", ang, l)
    for (x, ang) in ((6, 22.5), (16, 0), (32, 0), (42, -22.5)):
        pique_os(x, 58, 8, "z", ang, 6)
    # crânes encastrés au-dessus de la porte
    for x in (12, 24, 36):
        crane(x, 51.2, 0.1, encastre=True)
    # bougies au pied
    for (x, z, h) in ((3, -2.5, 6), (6, -3.5, 3.5), (45, -2.5, 7), (42, -3.8, 4)):
        bougie(x, z, 0, h)
    return list(mc.EL)


# ================================================================== autel v2 : fissures en relief qui luisent
def _masque_veines(n=128, graine=5, nb=6):
    """réseau de cassures : tracé anguleux, fin, qui se ramifie (masque principal, masque des branches)."""
    r = np.random.default_rng(graine)
    SSn = 4
    m = Image.new("L", (n * SSn, n * SSn), 0)
    d = ImageDraw.Draw(m)

    def fissure(x, y, a, pas, larg, prof):
        pts = [(x, y)]
        for _ in range(pas):
            a += r.normal(0, 0.55)
            l = r.uniform(4, 9) * SSn
            x += math.cos(a) * l
            y += math.sin(a) * l
            pts.append((x, y))
            if prof < 2 and r.random() < 0.22:
                fissure(x, y, a + r.choice([-1, 1]) * r.uniform(0.6, 1.2), int(pas * 0.45), max(1, larg - 1), prof + 1)
        d.line(pts, fill=255, width=int(larg * SSn))
    for _ in range(nb):
        x, y = r.uniform(0.1, 0.9) * n * SSn, r.uniform(0.1, 0.9) * n * SSn
        a = r.uniform(0, 2 * math.pi)
        fissure(x, y, a, 9, 2.2, 0)
        fissure(x, y, a + math.pi, 7, 2.0, 0)
    return m


def _pierre(n, g):
    r = np.random.default_rng(g)
    y, x = np.mgrid[0:n, 0:n]
    v = 50 + 9 * r.normal(0, 1, (n, n)) + 7 * np.sin(x / 5) * np.sin(y / 9)
    joint = ((y % 21) < 1) | (((x + (y // 21) * 13) % 29) < 1)
    v = np.where(joint, v * 0.55, v)
    p = np.zeros((n, n, 4), np.uint8)
    p[..., 0] = np.clip(v * 0.95, 0, 255)
    p[..., 1] = np.clip(v * 0.93, 0, 255)
    p[..., 2] = np.clip(v, 0, 255)
    p[..., 3] = 255
    return p


def textures_autel():
    T["pierre_nue"] = _pierre(64, 31)
    n = 128                                   # 128 px pour 32 unités : même finesse que la pierre (4 px / unité)

    def dil(b, k):
        im = Image.fromarray((b * 255).astype(np.uint8))
        return np.array(im.filter(ImageFilter.MaxFilter(2 * k + 1))) > 0

    for k, g in (("a", 5), ("b", 12), ("c", 23)):
        m = _masque_veines(n, g)
        d0 = np.array(m.resize((n, n), Image.LANCZOS)) > 100      # fond de la fissure
        d1, d2 = dil(d0, 1), dil(d0, 2)                           # la fente s'évase vers la surface (en V)
        levre = dil(d2, 1) & ~d2
        f = _pierre(n, 40 + g)
        f[levre, :3] = (f[levre, :3] * 0.6).astype(np.uint8)       # arête assombrie
        f[d2, 3] = 0
        T["fendue_" + k] = f
        rr = np.random.default_rng(g)
        for nom, anneau, col in (("paroi1_", d2 & ~d1, (58, 18, 16)), ("paroi2_", d1 & ~d0, (112, 26, 16))):
            p = np.zeros((n, n, 4), np.uint8)
            c = np.array(col, float)[None, None, :] * (0.85 + 0.3 * rr.random((n, n, 1)))
            p[..., :3] = np.clip(c, 0, 255)
            p[..., 3] = np.where(anneau, 255, 0)
            T[nom + k] = p
        coeur = np.array(m.filter(ImageFilter.MinFilter(5)).resize((n, n), Image.LANCZOS)) > 90
        l = np.zeros((n, n, 4), np.uint8)
        l[..., :3] = (190, 30, 14)
        l[coeur, :3] = (255, 150, 70)
        l[..., 3] = np.where(d1, 255, 0)
        T["lueur_" + k] = l
        halo = np.array(m.filter(ImageFilter.GaussianBlur(14)).resize((n, n), Image.LANCZOS), float) / 255
        h = np.zeros((n, n, 4), np.uint8)
        h[..., :3] = (200, 30, 16)
        h[..., 3] = np.where(d2, 0, np.clip(halo * 190, 0, 80)).astype(np.uint8)
        T["halo_" + k] = h
    T["sang_vif"] = uni((140, 10, 8), 16, 12, 8)


def _face(f, t, tex, face):
    e = mc.box(f, t, tex, faces=(face,))
    # proportions respectées : la texture n'est pas étirée sur les faces longues
    if face in ("north", "south"):
        w, h = t[0] - f[0], t[1] - f[1]
    elif face in ("east", "west"):
        w, h = t[2] - f[2], t[1] - f[1]
    else:
        w, h = t[0] - f[0], t[2] - f[2]
    uw, vh = min(16, w / 2), min(16, h / 2)
    uv = [round((16 - uw) / 2, 3), round((16 - vh) / 2, 3), round((16 + uw) / 2, 3), round((16 + vh) / 2, 3)]
    e["faces"][face]["uv"] = uv
    return e


def _coffre(x0, y0, z0, x1, y1, z1, k, lueur, prof=2.0, dessus=False):
    """bloc de pierre dont les faces latérales (et le dessus) sont fendues ; la lueur est posée en retrait."""
    faces = {"north": ([x0, y0, z0], [x1, y1, z0]), "south": ([x0, y0, z1], [x1, y1, z1]),
             "west": ([x0, y0, z0], [x0, y1, z1]), "east": ([x1, y0, z0], [x1, y1, z1])}
    if dessus:
        faces["up"] = ([x0, y1, z0], [x1, y1, z1])
    dec = {"north": (0, 0, prof), "south": (0, 0, -prof), "west": (prof, 0, 0), "east": (-prof, 0, 0), "up": (0, -prof, 0)}
    tex_f = {"north": "a", "south": "b", "west": "c", "east": "a", "up": "b"}
    for nom, (f, t) in faces.items():
        if lueur:
            d = dec[nom]
            _face([f[0] + d[0], f[1] + d[1], f[2] + d[2]], [t[0] + d[0], t[1] + d[1], t[2] + d[2]],
                  "lueur_" + tex_f[nom], nom)
            for frac, nm in ((0.35, "paroi1_"), (0.7, "paroi2_")):     # parois de la fente, de plus en plus rougies
                _face([f[0] + d[0] * frac, f[1] + d[1] * frac, f[2] + d[2] * frac],
                      [t[0] + d[0] * frac, t[1] + d[1] * frac, t[2] + d[2] * frac], nm + tex_f[nom], nom)
            o = [-x * 0.04 / prof for x in d]          # auréole : un cheveu devant la surface
            _face([f[0] + o[0], f[1] + o[1], f[2] + o[2]], [t[0] + o[0], t[1] + o[1], t[2] + o[2]],
                  "halo_" + tex_f[nom], nom)
        else:
            _face(f, t, "fendue_" + tex_f[nom], nom)
    if not lueur:
        # faces pleines restantes (dessous, et dessus si non fendu) + doublure intérieure sombre derrière la lueur
        mc.box([x0, y0, z0], [x1, y1, z1], "pierre_nue", faces=("down",) if dessus else ("down", "up"))
        mc.box([x0 + prof + 0.05, y0 + 0.05, z0 + prof + 0.05], [x1 - prof - 0.05, y1 - (prof + 0.05 if dessus else 0.05), z1 - prof - 0.05],
               "pierre_nue")


def autel_base():
    mc.EL.clear()
    mc.box([-1, 0, -1], [33, 3, 17], "pierre_nue")
    _coffre(1, 3, 1, 31, 13, 15, "a", False)
    _coffre(-0.5, 13, -0.5, 32.5, 16, 16.5, "b", False, prof=1.5, dessus=True)
    for (x, z, h) in ((2.5, 2.5, 7), (29.5, 2.5, 5.5), (3, 13, 4.5), (29, 13.5, 8), (24, 13, 3.5), (7, 13.5, 6)):
        bougie(x, z, 16, h, flamme=False)
    # coupe de pierre au centre, pleine de sang
    mc.box([14.4, 16, 7.4], [17.6, 16.8, 10.6], "pierre_nue")              # pied
    mc.box([13.6, 16.8, 6.6], [18.4, 17.6, 11.4], "pierre_nue")            # fond
    for (f, t) in (([13.2, 17.6, 6.2], [18.8, 19.4, 6.9]), ([13.2, 17.6, 11.1], [18.8, 19.4, 11.8]),
                   ([13.2, 17.6, 6.9], [13.9, 19.4, 11.1]), ([18.1, 17.6, 6.9], [18.8, 19.4, 11.1])):
        mc.box(f, t, "pierre_nue")                                         # bord de la coupe
    return list(mc.EL)


def autel_lueur():
    mc.EL.clear()
    _coffre(1, 3, 1, 31, 13, 15, "a", True)
    _coffre(-0.5, 13, -0.5, 32.5, 16, 16.5, "b", True, prof=1.5, dessus=True)
    mc.box([13.9, 18.9, 6.9], [18.1, 18.9, 11.1], "sang_vif", faces=("up",))   # sang dans la coupe
    plan_xy(16, 8.2, 0.93, 8.5, "sceau_encre")                                # le sceau, qui luit sur la face
    return list(mc.EL)


def autel_flammes():
    mc.EL.clear()
    for (x, z, h) in ((2.5, 2.5, 7), (29.5, 2.5, 5.5), (3, 13, 4.5), (29, 13.5, 8), (24, 13, 3.5), (7, 13.5, 6)):
        for ang in (45, -45):
            B([x - 0.75, 16 + h + 0.3, z], [x + 0.75, 16 + h + 2.6, z], "flamme",
              {"angle": ang, "axis": "y", "origin": [x, 16 + h, z]}, faces=("north", "south"))
    return list(mc.EL)
