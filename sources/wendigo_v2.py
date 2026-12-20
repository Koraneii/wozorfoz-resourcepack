"""Nouveau modèle du wendigo (Halloween 2027), « entre-deux » homme / bête.
Générateur paramétrique : chaque variante est un jeu de paramètres. Repère du modèle actuel
(px, tête vers +x, largeur centrée sur z = 8, pieds à y = 0), éléments regroupés par os."""
import math
import numpy as np
import modeles_couronne as mc
from render_mc import _rot

ANG = (-45, -22.5, 0, 22.5, 45)


def _q(a):
    return min(ANG, key=lambda v: abs(v - a))


def seg(p0, p1, w, d, tex, axe="z"):
    """barre de p0 à p1 dans le plan xy (rotation autour de z, angle arrondi), largeur w (x), épaisseur d (z)."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    # barre verticale (le long de y) qu'on penche : angle depuis la verticale
    ang = math.degrees(math.atan2(-dx, dy)) if dy >= 0 else math.degrees(math.atan2(dx, -dy))
    a = _q(ang)
    c = (p0 + p1) / 2
    z = p0[2]
    rot = {"angle": a, "axis": "z", "origin": [round(c[0], 3), round(c[1], 3), round(z, 3)]} if a else None
    return mc.box([c[0] - w / 2, c[1] - L / 2, z - d / 2], [c[0] + w / 2, c[1] + L / 2, z + d / 2], tex, rot)


def seg_x(p0, p1, w, d, tex):
    """barre de p0 à p1 dans le plan yz (rotation autour de x) : pour les bois et les doigts écartés."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    dz, dy = p1[2] - p0[2], p1[1] - p0[1]
    L = math.hypot(dz, dy)
    ang = math.degrees(math.atan2(dz, dy)) if dy >= 0 else math.degrees(math.atan2(-dz, -dy))
    a = _q(ang)
    c = (p0 + p1) / 2
    rot = {"angle": a, "axis": "x", "origin": [round(c[0], 3), round(c[1], 3), round(c[2], 3)]} if a else None
    return mc.box([c[0] - w / 2, c[1] - L / 2, c[2] - d / 2], [c[0] + w / 2, c[1] + L / 2, c[2] + d / 2], tex, rot)


_BOIS = None
PIVOTS = {}   # rempli par construire() : point d'articulation (px) de chaque os, pour le squelette


def bois_existants(base, ech, brise=False):
    """reprend les ramures du modèle actuel, déplacées sur la nouvelle tête (et mises à l'échelle)."""
    global _BOIS
    import json, copy
    if _BOIS is None:
        d = json.load(open("/home/claude/wozorfoz-resourcepack/pack/assets/wozorfoz/models/item/nature/wendigo.json"))
        _BOIS = [e for e in d["elements"] if (e["from"][1] + e["to"][1]) / 2 >= 16.3]
    ancre = np.array([12.73, 16.1, 8.0])
    out = []
    for e in _BOIS:
        if brise and (e["from"][2] + e["to"][2]) / 2 > 8 and e["from"][1] > 19.2:
            continue
        e2 = copy.deepcopy(e)
        e2["from"] = [float(v) for v in np.round(base + (np.array(e["from"]) - ancre) * ech, 3)]
        e2["to"] = [float(v) for v in np.round(base + (np.array(e["to"]) - ancre) * ech, 3)]
        if "rotation" in e2:
            e2["rotation"]["origin"] = [float(v) for v in np.round(base + (np.array(e["rotation"]["origin"]) - ancre) * ech, 3)]
        out.append(e2)
    return out


def construire(P):
    """renvoie {os: [éléments]} pour les paramètres P."""
    os_ = {}
    PIVOTS.clear()

    def os(nom):
        mc.EL.clear()
        return nom

    H = P["hauteur"]            # facteur global de hauteur
    lean = P["voute"]           # avancée du buste (px)
    # --- jambes (genou humain : vers l'avant)
    for c, z in (("g", 8 - P["hanches"]), ("d", 8 + P["hanches"])):
        hanche = (8.4, 9.2 * H, z)
        genou = (8.4 + 1.2, 5.4 * H, z)
        cheville = (8.2, 1.0, z)
        PIVOTS.update({"cuisse_" + c: hanche, "jambe_" + c: genou, "pied_" + c: cheville})
        os("cuisse_" + c)
        seg(hanche, genou, 1.15 * P.get("chair", 1), 1.15 * P.get("chair", 1), "peau_cendre")
        mc.box([hanche[0] - 0.5, hanche[1] - 0.9, z - 0.7], [hanche[0] + 0.5, hanche[1] + 0.2, z + 0.7], "os_sale")  # grand trochanter saillant
        os_["cuisse_" + c] = list(mc.EL)
        os("jambe_" + c)
        seg(genou, cheville, 0.85 * P.get("chair", 1), 0.85 * P.get("chair", 1), "peau_cendre")
        mc.box([genou[0] - 0.55, genou[1] - 0.6, z - 0.55], [genou[0] + 0.45, genou[1] + 0.5, z + 0.55], "os_sale")  # rotule
        os_["jambe_" + c] = list(mc.EL)
        os("pied_" + c)
        # pied mutilé : long, sans orteils, moignon arrondi, ergot de griffe
        mc.box([7.4, 0, z - 0.6], [10.0, 0.75, z + 0.6], "givre_main")
        mc.box([10.0, 0, z - 0.45], [10.6, 0.55, z + 0.45], "os_sale")
        mc.box([7.2, 0, z - 0.4], [7.6, 1.1, z + 0.4], "givre_main")                                    # talon
        if P["griffes_pieds"]:
            mc.box([10.6, 0, z - 0.15], [11.3, 0.25, z + 0.15], "griffe")
        os_["pied_" + c] = list(mc.EL)
    # --- tronc : bassin, taille creuse, cage thoracique, colonne saillante
    os("tronc")
    b = (8.4, 9.2 * H)
    taille = (8.6 + lean * 0.5, 11.6 * H)
    poitrine = (8.9 + lean * 1.3, 14.0 * H)
    epaules = (9.3 + lean * 2.2, 16.0 * H - lean * 0.35)
    ch = P.get("chair", 1)
    PIVOTS.update({"bassin": (b[0], b[1] - 0.2, 8), "tronc": (b[0], b[1], 8)})
    mc.box([b[0] - 1.1 * ch, b[1] - 0.6, 8 - 1.4 * ch], [b[0] + 1.0 * ch, b[1] + 0.9, 8 + 1.4 * ch], "peau_cendre")   # bassin
    seg((b[0], b[1], 8), (taille[0], taille[1], 8), 1.3 * ch, 1.5 * ch, "peau_cendre")                                # ventre creux
    c1 = seg((taille[0], taille[1], 8), (poitrine[0], poitrine[1], 8), 2.9 * ch, P["cage"], P.get("tex_cage", "cotes"))      # cage
    c2 = seg((poitrine[0], poitrine[1], 8), (epaules[0], epaules[1] - 0.4, 8), 2.5 * ch, P["cage"] - 0.3, P.get("tex_cage", "cotes"))
    if P.get("cotes_relief"):
        # côtes en relief sous la peau : anneaux à peine plus larges que la cage, dans le même repère qu'elle
        for e, n in ((c1, 4), (c2, 3)):
            f, t = e["from"], e["to"]
            for k in range(n):
                y = f[1] + (t[1] - f[1]) * (k + 0.6) / (n + 0.2)
                mc.box([f[0] - 0.09, y, f[2] - 0.09], [t[0] + 0.09, y + 0.3, t[2] + 0.09], "peau_tendue", e.get("rotation"))
    mc.box([epaules[0] - 0.7, epaules[1] - 0.6, 8 - P["epaules"]], [epaules[0] + 0.6, epaules[1] + 0.2, 8 + P["epaules"]], "peau_cendre")  # clavicules
    # vertèbres en relief le long du dos (côté -x)
    for k in range(7):
        t = k / 6
        x = b[0] - 0.9 + (epaules[0] - b[0]) * t - 0.25
        y = b[1] + 0.6 + (epaules[1] - b[1] - 0.8) * t
        mc.box([x - 0.45, y - 0.25, 7.75], [x + 0.05, y + 0.25, 8.25], "os_sale")
    style = P.get("manteau")
    if style:
        x0 = epaules[0] - 1.5
        L = {"lambeaux": 6.5, "loques": 10.5, "fourrure": 5.0}[style]
        bandes = ((-1.7, 0), (-0.6, -1.4), (0.5, -0.4), (1.6, -2.0)) if style != "loques" else \
                 ((-1.9, 0), (-1.1, -1.8), (-0.3, -0.5), (0.5, -2.6), (1.3, -0.9), (2.0, -1.6))
        tex = "fourrure" if style == "fourrure" else "manteau"
        for dz, dy in bandes:
            mc.box([x0 - 0.15, epaules[1] - L + dy, 8 + dz - 0.5], [x0 + 0.1, epaules[1] - 0.2, 8 + dz + 0.5], tex,
                   {"angle": -22.5, "axis": "z", "origin": [x0, epaules[1], 8]})
        # épaules couvertes (col de fourrure plus épais)
        e = 0.6 if style == "fourrure" else 0.25
        mc.box([epaules[0] - 1.3 - e, epaules[1] - 0.9 - e * 0.5, 8 - P["epaules"] - 0.2 - e], [epaules[0] + 0.3 + e * 0.4, epaules[1] + 0.35 + e, 8 + P["epaules"] + 0.2 + e], tex)
        if style == "loques":   # pans sur les côtés, jusqu'aux cuisses
            for dz in (-P["epaules"] - 0.35, P["epaules"] + 0.35):
                mc.box([epaules[0] - 1.2, epaules[1] - 8.5, 8 + dz - 0.08], [epaules[0] + 0.1, epaules[1] - 0.6, 8 + dz + 0.08], "manteau")
    if P.get("ceinture"):
        mc.box([b[0] - 1.25, b[1] + 0.3, 6.45], [b[0] + 1.15, b[1] + 0.9, 9.55], "ceinture")
        mc.box([b[0] - 1.35, b[1] - 1.6, 9.2], [b[0] - 1.15, b[1] + 0.3, 9.6], "ceinture")
    if P.get("plaies"):   # plaies ouvertes sur le flanc et la poitrine
        mc.box([poitrine[0] + 1.1, poitrine[1] - 1.2, 7.0], [poitrine[0] + 1.5, poitrine[1] + 0.4, 9.0], "plaie")
        mc.box([taille[0] + 0.4, taille[1] - 0.6, 7.1], [taille[0] + 0.8, taille[1] + 0.8, 8.2], "plaie")
    os_["tronc"] = list(mc.EL)
    # --- bras : très longs, mains humaines aux doigts démesurés
    LB = P["bras"]
    for c, s in (("g", -1), ("d", 1)):
        z = 8 + s * (P["epaules"] + 0.2)
        ep = (epaules[0] - 0.1, epaules[1] - 0.3, z)
        coude = (ep[0] + 0.4, ep[1] - 4.6 * LB, z)
        poignet = (coude[0] + 0.8, coude[1] - 4.2 * LB, z)
        PIVOTS.update({"bras_" + c: ep, "avbras_" + c: coude, "main_" + c: poignet})
        os("bras_" + c)
        seg(ep, coude, 0.8 * P.get("chair", 1), 0.8 * P.get("chair", 1), "peau_cendre")
        mc.box([ep[0] - 0.55, ep[1] - 0.5, z - 0.55], [ep[0] + 0.55, ep[1] + 0.5, z + 0.55], "os_sale")  # tête de l'humérus
        os_["bras_" + c] = list(mc.EL)
        os("avbras_" + c)
        seg(coude, poignet, 0.65 * P.get("chair", 1), 0.65 * P.get("chair", 1), "peau_avbras")
        mc.box([coude[0] - 0.5, coude[1] - 0.45, z - 0.4], [coude[0] + 0.2, coude[1] + 0.35, z + 0.4], "os_sale")  # olécrane
        os_["avbras_" + c] = list(mc.EL)
        os("main_" + c)
        # au repos, la paume regarde le corps : main à plat dans le plan x-y, doigts alignés d'avant en arrière,
        # qui se recourbent vers la cuisse (vers l'intérieur, z -> 8)
        dedans = -s
        mc.box([poignet[0] - 0.6, poignet[1] - 1.4, z - 0.25], [poignet[0] + 0.6, poignet[1], z + 0.25], "givre_main")  # paume
        LD = P["doigts"]
        for k, dx in enumerate((0.45, 0.15, -0.15, -0.45)):
            l = LD * (0.85 if k in (0, 3) else 1.0)
            f0 = (poignet[0] + dx, poignet[1] - 1.35, z)
            f1 = (f0[0], f0[1] - l * 0.55, z + dedans * 0.3)
            f2 = (f0[0], f1[1] - l * 0.45, z + dedans * 0.75)
            seg_x(f0, f1, 0.22, 0.22, "givre_main")
            seg_x(f1, f2, 0.18, 0.18, "peau_ext")
            seg_x(f2, (f2[0], f2[1] - 0.5, f2[2] + dedans * 0.45), 0.14, 0.14, "griffe")
        # pouce, côté avant, qui pointe vers le bas et l'intérieur
        seg_x((poignet[0] + 0.65, poignet[1] - 0.5, z), (poignet[0] + 0.75, poignet[1] - 1.6, z + dedans * 0.5), 0.2, 0.2, "peau_cendre")
        os_["main_" + c] = list(mc.EL)
    # --- tête : cou décharné, crâne de cerf, mâchoire et crocs, bois
    os("tete")
    cou0 = (epaules[0] + 0.3, epaules[1] - 0.2, 8)
    t = (cou0[0] + 1.8, cou0[1] + 0.5 * P["tete_haut"], 8)
    PIVOTS["tete"] = cou0
    seg(cou0, t, 0.8 * P.get("chair", 1), 0.8 * P.get("chair", 1), "peau_cendre")
    for k in range(3):                                                    # vertèbres du cou
        x = cou0[0] + (t[0] - cou0[0]) * (k + 0.5) / 3 - 0.2
        y = cou0[1] + (t[1] - cou0[1]) * (k + 0.5) / 3 + 0.45
        mc.box([x - 0.25, y - 0.2, 7.75], [x + 0.25, y + 0.2, 8.25], "os_sale")
    T = 1.45
    hx, hy = t[0] + 0.5, t[1] + 0.4
    machoire = []

    def B(f, to, tex, rot=None):
        """élément de la tête (unités T autour de hx, hy) ; rot == "M" : élément de la mâchoire (os à part, fermée)."""
        e = mc.box([hx + f[0] * T, hy + f[1] * T, 8 + f[2] * T], [hx + to[0] * T, hy + to[1] * T, 8 + to[2] * T], tex,
                   None if rot == "M" else rot)
        if rot == "M":
            mc.EL.remove(e)
            machoire.append(e)
        return e
    m = P.get("museau", 1.0)
    # boîte crânienne arrondie en gradins, arcade sourcilière, pommettes
    B((-0.9, -0.6, -0.75), (0.75, 0.8, 0.75), "crane")
    B((-0.75, 0.8, -0.6), (0.55, 1.0, 0.6), "crane")
    B((-1.05, -0.4, -0.55), (-0.9, 0.6, 0.55), "crane")
    B((0.55, 0.42, -0.85), (1.0, 0.72, 0.85), "crane")                 # arcade
    B((0.55, -0.55, -0.88), (1.35, -0.12, 0.88), "crane")              # pommettes
    # orbites creuses (fond noir en retrait) et l'œil qui luit au fond
    for sz in (-1, 1):
        z0, z1 = sorted((0.75 * sz, 0.79 * sz))
        B((0.2, -0.05, z0), (0.95, 0.45, z1), "orbite")                       # orbite : plaque noire en retrait
        z0, z1 = sorted((0.77 * sz, 0.83 * sz))
        B((0.47, 0.1, z0), (0.7, 0.3, z1), "oeil")
    # museau effilé, cavité nasale
    B((0.95, -0.55, -0.5), (0.95 + 1.5 * m, 0.32, 0.5), "crane")
    B((0.95 + 1.5 * m, -0.5, -0.38), (0.95 + 2.3 * m, 0.12, 0.38), "crane")
    B((0.95 + 2.3 * m, -0.45, -0.28), (0.95 + 2.6 * m, 0.0, 0.28), "crane")
    B((0.95 + 1.6 * m, 0.12, -0.22), (0.95 + 2.45 * m, 0.16, 0.22), "nez")
    # dents du haut : une rangée, deux crocs plus longs
    for k in range(6):
        x = 1.15 + k * 0.33 * m
        long_ = 0.42 if k == 1 else 0.2
        for sz in (-1, 1):
            B((x, -0.55 - long_, 0.3 * sz - 0.07), (x + 0.16, -0.55, 0.3 * sz + 0.07), "dent")
    # mâchoire inférieure entrouverte, avec ses dents
    # mâchoire : os à part (articulée sous l'arrière du crâne), modélisée fermée ; les poses l'ouvrent
    rj = "M"
    PIVOTS["machoire"] = (hx + 0.5 * T, hy - 0.7 * T, 8.0)
    B((0.5, -1.15, -0.42), (0.5 + 2.1 * m, -0.82, 0.42), "crane", rj)
    for k in range(5):
        x = 1.0 + k * 0.33 * m
        for sz in (-1, 1):
            B((x, -0.82, 0.3 * sz - 0.06), (x + 0.15, -0.6, 0.3 * sz + 0.06), "dent", rj)
    if P["sang"]:   # sang : enduit fin au menton, filets qui pendent, gencives et commissures tachées
        x1 = 0.5 + 2.1 * m
        B((x1 - 0.25, -1.17, -0.44), (x1 + 0.02, -0.95, 0.44), "sang", rj)          # menton trempé
        for zc, l in ((-0.3, 0.55), (-0.05, 0.9), (0.18, 0.35), (0.34, 0.7)):     # filets pendants
            B((x1 - 0.2, -1.17 - l, zc - 0.04), (x1 - 0.12, -1.17, zc + 0.04), "sang", rj)
            B((x1 - 0.22, -1.17 - l - 0.08, zc - 0.06), (x1 - 0.1, -1.17 - l, zc + 0.06), "sang", rj)   # goutte
        for sz in (-1, 1):
            z0, z1 = sorted((0.42 * sz, 0.44 * sz))
            B((0.9, -1.05, z0), (x1, -0.84, z1), "sang", rj)                       # gencive basse
            z0, z1 = sorted((0.5 * sz, 0.52 * sz))
            B((0.95 + 1.4 * m, -0.55, z0), (0.95 + 2.1 * m, -0.4, z1), "sang")      # gencive haute
            B((1.0, -0.62, z0), (1.12, -0.1, z1), "sang")                            # commissure qui coule
    nb = len(mc.EL)
    mc.EL.extend(bois_existants(np.array([hx - 0.1 * T, hy + 0.85 * T, 8.0]), P["bois_ech"], P["bois_brise"]))
    if P.get("bois_tex"):
        for e in mc.EL[nb:]:
            for fd in e["faces"].values():
                if fd["texture"] == "#bois_sombre":
                    fd["texture"] = "#" + P["bois_tex"]
    os_["tete"] = list(mc.EL)
    os_["machoire"] = machoire
    return os_


B_ = dict(hauteur=1.12, voute=1.8, hanches=0.95, epaules=1.8, cage=2.0, bras=1.22, doigts=2.1,
          tete_haut=0.2, sang=True, griffes_pieds=True, bois_ech=1.0, bois_brise=True)
MELANGE = dict(B_, manteau=None, plaies=True, bois_tex="bois_givre", chair=1.35, cage=2.9, epaules=2.15,
               hanches=1.1, tex_cage="peau_creuse", cotes_relief=True)
FINITIONS = {
    "1 — Givre": dict(B_, manteau="lambeaux", bois_tex="bois_givre"),
    "2 — Charogne": dict(B_, manteau="loques", plaies=True),
    "3 — Trappeur": dict(B_, manteau="fourrure", ceinture=True, museau=0.8),
}
# textures propres à chaque finition (le reste : textures communes)
TEX_MELANGE = {"peau_ext": "givre_sang", "peau_avbras": "givre_doux"}
TEX_FINITIONS = {"1 — Givre": {"peau_ext": "givre", "peau_avbras": "givre_doux"},
                 "2 — Charogne": {"peau_ext": "peau_sang", "peau_avbras": "peau_cendre"},
                 "3 — Trappeur": {"peau_ext": "peau_cendre", "peau_avbras": "peau_cendre"}}

VARIANTES = {
    "A — l'homme affamé": dict(hauteur=1.0, voute=1.0, hanches=1.0, epaules=1.9, cage=2.2, bras=1.0, doigts=1.5,
                               tete_haut=0.6, manteau="lambeaux", ceinture=True, sang=True, griffes_pieds=False,
                               bois_ech=0.8, bois_brise=False),
    "B — l'entre-deux": dict(hauteur=1.12, voute=1.8, hanches=0.95, epaules=1.8, cage=2.0, bras=1.22, doigts=2.1,
                             tete_haut=0.2, manteau="lambeaux", ceinture=False, sang=True, griffes_pieds=True,
                             bois_ech=1.0, bois_brise=True),
    "C — la bête": dict(hauteur=1.25, voute=2.8, hanches=0.85, epaules=1.6, cage=1.8, bras=1.45, doigts=2.6,
                        tete_haut=-0.4, manteau=False, ceinture=False, sang=True, griffes_pieds=True,
                        bois_ech=1.15, bois_brise=False),
}
