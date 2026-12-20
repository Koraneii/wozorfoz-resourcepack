"""Découpe du wendigo en os (parties articulées) et cinématique directe, en coordonnées du modèle (px)."""
import json, math
import numpy as np

SRC = "/home/claude/wozorfoz-resourcepack/pack/assets/wozorfoz/models/item/nature/wendigo.json"

# os : parent, pivot (px, repère du modèle)
OS = {
    "bassin":  (None,      (8.4, 8.6, 8.0)),
    "tronc":   ("bassin",  (8.4, 8.8, 8.0)),
    "tete":    ("tronc",   (11.3, 13.9, 8.0)),
    "bras_g":  ("tronc",   (11.4, 13.4, 5.9)),
    "bras_d":  ("tronc",   (11.4, 13.4, 10.1)),
    "avbras_g": ("bras_g", (12.0, 9.3, 5.9)),
    "avbras_d": ("bras_d", (12.0, 9.3, 10.1)),
    "main_g": ("avbras_g", (12.3, 4.6, 5.9)),
    "main_d": ("avbras_d", (12.3, 4.6, 10.1)),
    "cuisse_g": ("bassin", (8.6, 8.4, 6.9)),
    "cuisse_d": ("bassin", (8.6, 8.4, 9.1)),
    "jambe_g": ("cuisse_g", (8.4, 5.4, 6.9)),
    "jambe_d": ("cuisse_d", (8.4, 5.4, 9.1)),
    "pied_g": ("jambe_g", (8.0, 0.55, 6.9)),
    "pied_d": ("jambe_d", (8.0, 0.55, 9.1)),
    "machoire": ("tete", (13.0, 14.6, 8.0)),
}


def centre(e):
    return [(e["from"][i] + e["to"][i]) / 2 for i in range(3)]


def classer(e):
    x, y, z = centre(e)
    cote = "g" if z < 8 else "d"
    if y >= 13.9 and x >= 10.6 or y >= 15.5:
        return "tete"
    if x >= 10.95 and y < 13.9 and (z < 7.0 or z > 9.0):
        return ("bras_" if y >= 9.35 else "avbras_" if y >= 4.6 else "main_") + cote
    if y < 8.75 and x < 10.5:
        return ("cuisse_" if y >= 5.45 else "jambe_" if y >= 0.5 else "pied_") + cote
    return "tronc"


def charger():
    d = json.load(open(SRC))
    parts = {k: [] for k in OS}
    for e in d["elements"]:
        parts[classer(e)].append(e)
    return d, parts


def rot_axe(axe, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axe == "x":
        R = [[1, 0, 0], [0, c, -s], [0, s, c]]
    elif axe == "y":
        R = [[c, 0, s], [0, 1, 0], [-s, 0, c]]
    else:
        R = [[c, -s, 0], [s, c, 0], [0, 0, 1]]
    M = np.eye(4)
    M[:3, :3] = R
    return M


def autour(P, R):
    T = np.eye(4); T[:3, 3] = P
    Ti = np.eye(4); Ti[:3, 3] = -np.asarray(P)
    return T @ R @ Ti


def pose_monde(pose):
    """pose : os -> (rx, ry, rz) en degrés (+ 'bassin_t' : translation px). Renvoie os -> matrice 4x4 (repère modèle)."""
    W = {}
    for os_, (par, P) in OS.items():
        rx, ry, rz = pose.get(os_, (0, 0, 0))
        R = rot_axe("y", ry) @ rot_axe("z", rz) @ rot_axe("x", rx)
        L = autour(P, R)
        if os_ == "bassin":
            T = np.eye(4); T[:3, 3] = pose.get("bassin_t", (0, 0, 0))
            L = T @ L
        W[os_] = (W[par] @ L) if par else L
    return W


def coins(e):
    f, t = e["from"], e["to"]
    import itertools
    P = np.array([[x, y, z] for x in (f[0], t[0]) for y in (f[1], t[1]) for z in (f[2], t[2])], float)
    r = e.get("rotation")
    if r:
        from render_mc import _rot
        P = _rot(P, r)
    return P


def _poser(pose, parts, sol=True):
    """applique la pose et recale le bassin pour que le pied le plus bas touche le sol (y = 0)."""
    pose = dict(pose)
    for c in ("g", "d"):
        if "pied_" + c not in pose:
            a = pose.get("cuisse_" + c, (0, 0, 0))[2] + pose.get("jambe_" + c, (0, 0, 0))[2]
            pose["pied_" + c] = (0, 0, -a)
    W = pose_monde(pose)
    if sol:
        ymin = 1e9
        for b in ("jambe_g", "jambe_d", "pied_g", "pied_d"):
            for e in parts[b]:
                P = coins(e) @ W[b][:3, :3].T + W[b][:3, 3]
                ymin = min(ymin, P[:, 1].min())
        t = list(pose.get("bassin_t", (0, 0, 0)))
        t[1] -= ymin
        pose["bassin_t"] = tuple(t)
        W = pose_monde(pose)
    return W, pose


def bas(W, parts, os_):
    y = 1e9
    for e in parts[os_]:
        P = coins(e) @ W[os_][:3, :3].T + W[os_][:3, 3]
        y = min(y, P[:, 1].min())
    return y


def poser(pose, parts, sol=True):
    """comme _poser, et pour chaque côté listé dans pose['_main_sol'], ajuste l'épaule pour poser la main au sol."""
    pose = dict(pose)
    for c in pose.pop("_main_sol", []):
        b = "bras_" + c
        rx, ry, rz0 = pose.get(b, (0, 0, 0))
        meilleur = None
        for k in range(-70, 71):
            pose[b] = (rx, ry, rz0 + k)
            W, _ = _poser(pose, parts, sol)
            e = abs(bas(W, parts, "main_" + c) - 0.25) + abs(k) * 0.004
            if meilleur is None or e < meilleur[0]:
                meilleur = (e, rz0 + k)
        pose[b] = (rx, ry, meilleur[1])
    return _poser(pose, parts, sol)
