"""Porte scellée du Sanctuaire : cadre fixe, vantaux en fragments (voxels d'un pixel, fentes d'un pixel), lueur derrière."""
import numpy as np
import modeles_couronne as mc
import modeles_sanctuaire as ms
import modeles_autel_fragments as mf


def vantaux(graine=11, nfrag=18):
    # grille : 1 voxel = 1 pixel ; vantaux x 8..40, y 0..50, z 6..10
    X, Y, Z = 32, 50, 4
    occ = np.ones((X, Y, Z), bool)
    r = np.random.default_rng(graine)
    pts = np.argwhere(occ)
    graines = pts[r.choice(len(pts), nfrag, replace=False)].astype(float)
    for _ in range(6):
        d = ((pts[:, None, :2] - graines[None, :, :2]) ** 2).sum(-1)
        lab = d.argmin(1)
        for k in range(nfrag):
            if (lab == k).any():
                graines[k] = pts[lab == k].mean(0)
    d = ((pts[:, None, :2] - graines[None, :, :2]) ** 2).sum(-1)
    L = -np.ones(occ.shape, int)
    L[tuple(pts.T)] = d.argmin(1)
    # la jointure centrale entre les deux vantaux est aussi une fente
    L[16, :, :] = -1
    G = L.copy()
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        sh = np.roll(L, (dx, dy), (0, 1))
        bord = (L >= 0) & (sh >= 0) & (sh < L)
        if dx == 1: bord[0, :, :] = False
        if dx == -1: bord[-1, :, :] = False
        if dy == 1: bord[:, 0, :] = False
        if dy == -1: bord[:, -1, :] = False
        G[bord] = -1
    frags = []
    for k in range(nfrag):
        mc.EL.clear()
        for f, t in mf.boites(G == k):
            mc.box([f[0] + 8.0, float(f[1]), f[2] + 6.0], [t[0] + 8.0, float(t[1]), t[2] + 6.0], "pierre_nue")
        c = graines[k]
        frags.append((list(mc.EL), np.array([c[0] + 8, c[1], 8.0])))
    return frags


def cadre():
    mc.EL.clear()
    B = mc.box
    B([0, 4, 0], [8, 50, 16], "brique")
    B([40, 4, 0], [48, 50, 16], "brique")
    B([-1, 0, -1], [9, 4, 17], "poli")
    B([39, 0, -1], [49, 4, 17], "poli")
    # fronton à gradins directement au-dessus de la porte (sans linteau saillant)
    for (x0, x1, y0, y1) in ((0, 48, 50, 53), (4, 44, 53, 56), (10, 38, 56, 58.5), (18, 30, 58.5, 59)):
        B([x0, y0, 0], [x1, y1, 16], "poli")
    for (x, z, h) in ((3, -2.5, 6), (6, -3.5, 3.5), (45, -2.5, 7), (42, -3.8, 4)):
        ms.bougie(x, z, 0, h, flamme=False)
    return list(mc.EL)


def sceau_et_chaines():
    mc.EL.clear()
    for (ang, z) in ((45, 5.2), (-45, 4.7)):
        ms.B([3, 25.6, z - 0.15], [45, 28.9, z + 0.15], "chaine", {"angle": ang, "axis": "z", "origin": [24, 27.25, z]},
             faces=("north", "south"))
    for (x, y) in ((9.2, 12.4), (38.8, 12.4), (9.2, 42.1), (38.8, 42.1)):
        mc.box([x - 1, y - 1, 4.2], [x + 1, y + 1, 6], "chaine_f")
    mc.box([16, 19, 3.6], [32, 35, 5.8], "poli")
    mc.box([17.5, 17.5, 3.8], [30.5, 36.5, 5.8], "poli")
    mc.box([14.5, 20.5, 3.8], [33.5, 33.5, 5.8], "poli")
    return list(mc.EL)


def lueur():
    mc.EL.clear()
    mc.box([8, 0, 10.6], [40, 50, 10.6], "braise", faces=("north",))     # le sanctuaire rougeoie derrière la porte
    return list(mc.EL)


def sceau():
    mc.EL.clear()
    ms.plan_xy(24, 27, 3.5, 15, "sceau_encre")
    return list(mc.EL)


def flammes():
    mc.EL.clear()
    for (x, z, h) in ((3, -2.5, 6), (6, -3.5, 3.5), (45, -2.5, 7), (42, -3.8, 4)):
        for ang in (45, -45):
            ms.B([x - 0.75, h + 0.3, z], [x + 0.75, h + 2.6, z], "flamme",
                 {"angle": ang, "axis": "y", "origin": [x, h, z]}, faces=("north", "south"))
    return list(mc.EL)
