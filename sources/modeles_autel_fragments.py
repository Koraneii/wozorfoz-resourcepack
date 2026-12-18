"""Autel en fragments : coquille de pierre découpée (Voronoï 3D) avec fentes d'un pixel, braise au cœur."""
import numpy as np
import modeles_couronne as mc
import modeles_sanctuaire as ms

def voxels(graine=7, nfrag=14, coque=3):
    X, Y, Z = 32, 16, 16
    occ = np.zeros((X, Y, Z), bool)
    occ[1:31, 3:13, 1:15] = True          # corps
    occ[0:32, 13:16, 0:16] = True         # table
    # coquille : on vide l'intérieur pour y loger la braise
    from itertools import product
    inside = np.zeros_like(occ)
    inside[1 + coque:31 - coque, 3 + coque:13, 1 + coque:15 - coque] = True
    inside[1 + coque:31 - coque, 13:16 - coque, 1 + coque:15 - coque] = True
    occ &= ~inside
    r = np.random.default_rng(graine)
    # germes répartis sur la surface
    pts = np.argwhere(occ)
    graines = pts[r.choice(len(pts), nfrag, replace=False)].astype(float)
    # affinage façon k-moyennes pour des morceaux de taille comparable
    for _ in range(6):
        d = ((pts[:, None, :] - graines[None, :, :]) ** 2 * np.array([1, 1.6, 1])).sum(-1)
        lab = d.argmin(1)
        for k in range(nfrag):
            if (lab == k).any():
                graines[k] = pts[lab == k].mean(0)
    d = ((pts[:, None, :] - graines[None, :, :]) ** 2 * np.array([1, 1.6, 1])).sum(-1)
    lab_v = d.argmin(1)
    L = -np.ones(occ.shape, int)
    L[tuple(pts.T)] = lab_v
    # fente d'un pixel : un voxel disparaît s'il touche un fragment de numéro plus petit
    G = L.copy()
    for dx, dy, dz in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
        sh = np.roll(L, (dx, dy, dz), (0, 1, 2))
        bord = (L >= 0) & (sh >= 0) & (sh < L)
        G[bord] = -1
    return G, nfrag, graines

def boites(mask):
    """maillage glouton : fusionne les voxels en boîtes."""
    m = mask.copy()
    out = []
    X, Y, Z = m.shape
    for x in range(X):
        for y in range(Y):
            for z in range(Z):
                if not m[x, y, z]:
                    continue
                x2 = x
                while x2 + 1 < X and m[x2 + 1, y, z]: x2 += 1
                z2 = z
                while z2 + 1 < Z and m[x:x2 + 1, y, z2 + 1].all(): z2 += 1
                y2 = y
                while y2 + 1 < Y and m[x:x2 + 1, y2 + 1, z:z2 + 1].all(): y2 += 1
                m[x:x2 + 1, y:y2 + 1, z:z2 + 1] = False
                out.append(((x, y, z), (x2 + 1, y2 + 1, z2 + 1)))
    return out

def fragments():
    G, n, gr = voxels()
    frags = []
    for k in range(n):
        mc.EL.clear()
        for f, t in boites(G == k):
            mc.box(list(map(float, f)), list(map(float, t)), "pierre_nue")
        frags.append((list(mc.EL), gr[k]))
    return frags

def socle_et_dessus():
    mc.EL.clear()
    mc.box([-1, 0, -1], [33, 3, 17], "pierre_nue")
    for (x, z, h) in ((2.5, 2.5, 7), (29.5, 2.5, 5.5), (3, 13, 4.5), (29, 13.5, 8), (24, 13, 3.5), (7, 13.5, 6)):
        ms.bougie(x, z, 16, h, flamme=False)
    mc.box([14.4, 16, 7.4], [17.6, 16.8, 10.6], "pierre_nue")
    mc.box([13.6, 16.8, 6.6], [18.4, 17.6, 11.4], "pierre_nue")
    for (f, t) in (([13.2, 17.6, 6.2], [18.8, 19.4, 6.9]), ([13.2, 17.6, 11.1], [18.8, 19.4, 11.8]),
                   ([13.2, 17.6, 6.9], [13.9, 19.4, 11.1]), ([18.1, 17.6, 6.9], [18.8, 19.4, 11.1])):
        mc.box(f, t, "pierre_nue")
    return list(mc.EL)

def coeur():
    mc.EL.clear()
    mc.box([3.2, 3.2, 3.2], [28.8, 15.6, 12.8], "braise")
    mc.box([13.9, 18.9, 6.9], [18.1, 18.9, 11.1], "sang_vif", faces=("up",))
    return list(mc.EL)
