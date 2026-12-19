"""Rendu logiciel d'un modèle Minecraft (elements JSON) pour les aperçus.
Projection orthographique, z-buffer, textures, ombrage des faces façon Minecraft."""
import math
import numpy as np
import cv2
from PIL import Image

SHADE = {"up": 1.0, "down": 0.5, "north": 0.8, "south": 0.8, "east": 0.6, "west": 0.6}


def _rot(p, rot):
    if not rot:
        return p
    a = math.radians(rot["angle"])
    o = np.array(rot["origin"], float)
    q = p - o
    c, s = math.cos(a), math.sin(a)
    x, y, z = q[..., 0], q[..., 1], q[..., 2]
    if rot["axis"] == "x":
        y, z = y * c - z * s, y * s + z * c
    elif rot["axis"] == "y":
        x, z = x * c + z * s, -x * s + z * c
    else:
        x, y = x * c - y * s, x * s + y * c
    return np.stack([x, y, z], -1) + o


def face_corners(f, t, face):
    """Coins (haut-gauche, haut-droit, bas-gauche) dans l'ordre des UV Minecraft."""
    x0, y0, z0 = f
    x1, y1, z1 = t
    if face == "north":
        return [(x1, y1, z0), (x0, y1, z0), (x1, y0, z0)]
    if face == "south":
        return [(x0, y1, z1), (x1, y1, z1), (x0, y0, z1)]
    if face == "west":
        return [(x0, y1, z0), (x0, y1, z1), (x0, y0, z0)]
    if face == "east":
        return [(x1, y1, z1), (x1, y1, z0), (x1, y0, z1)]
    if face == "up":
        return [(x0, y1, z0), (x1, y1, z0), (x0, y1, z1)]
    return [(x0, y0, z1), (x1, y0, z1), (x0, y0, z0)]


def auto_uv(f, t, face):
    x0, y0, z0 = f
    x1, y1, z1 = t
    if face in ("north", "south"):
        return [x0, 16 - y1, x1, 16 - y0]
    if face in ("east", "west"):
        return [z0, 16 - y1, z1, 16 - y0]
    return [x0, z0, x1, z1]


def render(model, textures, size=600, yaw=35, pitch=25, zoom=1.0, center=(8, 16, 8),
           bg=(34, 30, 38), light=1.0, ss=2):
    """textures: dict nom -> np.array HxWx4 uint8 (RGBA)."""
    S = size * ss
    zb = np.full((S, S), -1e9, np.float32)
    img = np.zeros((S, S, 3), np.float32)
    img[:] = bg
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    scale = S / 40 * zoom
    cen = np.array(center, float)

    def proj(p):
        q = np.asarray(p, float) - cen
        x = q[..., 0] * cy - q[..., 2] * sy
        z = q[..., 0] * sy + q[..., 2] * cy
        y = q[..., 1]
        y2 = y * cp - z * sp
        z2 = y * sp + z * cp
        return np.stack([S / 2 + x * scale, S / 2 - y2 * scale, z2], -1)

    texmap = model.get("textures", {})
    for el in model["elements"]:
        f, t = el["from"], el["to"]
        rot = el.get("rotation")
        for face, fd in el["faces"].items():
            tex_ref = fd["texture"].lstrip("#")
            tname = texmap.get(tex_ref, tex_ref).split("/")[-1]
            tex = textures[tname]
            th, tw = tex.shape[:2]
            uvv = fd.get("uv") or auto_uv(f, t, face)
            c = np.array(face_corners(f, t, face), float)
            c = _rot(c, rot)
            if "M" in el:
                M = np.asarray(el["M"], float)
                c = c @ M[:3, :3].T + M[:3, 3]
            P = proj(c)
            a, b, d = P[0], P[1], P[2]
            # normale (pour l'élimination des faces arrière) : (b-a) x (d-a) en z écran
            e1, e2 = b[:2] - a[:2], d[:2] - a[:2]
            det = e1[0] * e2[1] - e1[1] * e2[0]
            if abs(det) < 1e-6:
                continue
            quad = np.array([a[:2], b[:2], b[:2] + e2, d[:2]])
            x0, y0 = np.floor(quad.min(0)).astype(int)
            x1, y1 = np.ceil(quad.max(0)).astype(int)
            x0, y0 = max(x0, 0), max(y0, 0)
            x1, y1 = min(x1, S - 1), min(y1, S - 1)
            if x1 < x0 or y1 < y0:
                continue
            ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1].astype(np.float32)
            px, py = xs + 0.5 - a[0], ys + 0.5 - a[1]
            u = (px * e2[1] - py * e2[0]) / det
            v = (e1[0] * py - e1[1] * px) / det
            m = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
            if not m.any():
                continue
            z = a[2] + u * (b[2] - a[2]) + v * (d[2] - a[2])
            # rotation des uv de la face
            r = fd.get("rotation", 0) % 360
            uu, vv = u, v
            if r == 90:
                uu, vv = v, 1 - u
            elif r == 180:
                uu, vv = 1 - u, 1 - v
            elif r == 270:
                uu, vv = 1 - v, u
            tu = uvv[0] + uu * (uvv[2] - uvv[0])
            tv = uvv[1] + vv * (uvv[3] - uvv[1])
            ix = np.clip((tu / 16 * tw).astype(int), 0, tw - 1)
            iy = np.clip((tv / 16 * th).astype(int), 0, th - 1)
            col = tex[iy, ix]
            m &= col[..., 3] > 10
            # normale réelle pour l'ombrage (après rotation)
            n3 = np.cross(c[1] - c[0], c[2] - c[0])
            n3 /= np.linalg.norm(n3) + 1e-9
            base = {"up": (0, 1, 0), "down": (0, -1, 0), "north": (0, 0, -1), "south": (0, 0, 1),
                    "east": (1, 0, 0), "west": (-1, 0, 0)}[face]
            if np.dot(n3, base) < 0:
                n3 = -n3
            sh = 0.55 + 0.25 * n3[1] + 0.12 * abs(n3[2]) + 0.04 * abs(n3[0]) if True else 1
            sh = max(0.45, min(1.0, 0.5 * SHADE[face] + 0.5 * (0.62 + 0.38 * n3[1] + 0.1 * abs(n3[2]))))
            if fd.get("_emissive"):
                sh = 1.0
            sh *= light
            zz = zb[y0:y1 + 1, x0:x1 + 1]
            m &= z > zz
            al = col[..., 3:4].astype(np.float32) / 255
            opaque = m & (col[..., 3] >= 250)
            transl = m & (col[..., 3] < 250)
            zz[opaque] = z[opaque]
            block = img[y0:y1 + 1, x0:x1 + 1]
            block[opaque] = col[..., :3][opaque] * sh
            if transl.any():
                block[transl] = block[transl] * (1 - al[transl]) + col[..., :3][transl] * sh * al[transl]
    out = np.clip(img, 0, 255).astype(np.uint8)
    out = cv2.resize(out, (size, size), interpolation=cv2.INTER_AREA)
    return Image.fromarray(out)


def load_textures(folder, names):
    d = {}
    for n in names:
        d[n] = np.array(Image.open(f"{folder}/{n}.png").convert("RGBA"))
    return d
