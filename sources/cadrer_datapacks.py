"""Cadrage des décors fixes des datapacks : sans largeur ni hauteur, le jeu dessine un objet même derrière le joueur.

- ajoute width/height aux commandes summon item_display des décors fixes (futurs objets) ;
- crée /function <datapack>:optimiser pour ceux déjà posés.
Relançable sans risque (à refaire si un datapack est régénéré). wz_scene a son propre cadrage dans gen_scene.py.
La boîte du jeu part de l'entité vers le haut, élargie de 0,5 bloc : un objet qui pend plus bas n'est pas cadré."""
import json, os, re, sys, zipfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_mc import _rot
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = f"{RACINE}/pack/assets/wozorfoz"
# pièces animées ou mobiles : leur taille change en cours de route
ANIMES = re.compile(r"horloge_[hms]$|nature_(autel|porte|brume|sceau)|wendigo|antre")
VARIANTES = {"etendard": re.compile(r"etendard(_\w+)?$")}      # modèles échangés en cours de route : on prend le plus grand

def refs(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "model" and isinstance(v, str): yield v
            else: yield from refs(v)
    elif isinstance(o, list):
        for v in o: yield from refs(v)

def points(modele):
    """Sommets du modèle dans la vue « fixed », en blocs autour de l'entité."""
    out = []
    for m in refs(json.load(open(f"{A}/items/{modele}.json"))):
        if not m.startswith("wozorfoz:"): return None
        d = json.load(open(f"{A}/models/{m.split(':')[1]}.json"))
        if "elements" not in d: return None
        f = d.get("display", {}).get("fixed", {})
        p = np.vstack([_rot(np.array([[x, y, z] for x in (e["from"][0], e["to"][0]) for y in (e["from"][1], e["to"][1]) for z in (e["from"][2], e["to"][2])], float),
                            e["rotation"] if "angle" in e.get("rotation", {}) else None) for e in d["elements"]])
        p = (p / 16 - .5) * np.array(f.get("scale", [1, 1, 1]))
        for axe, a in zip("zyx", reversed(f.get("rotation", [0, 0, 0]))): p = _rot(p, {"angle": a, "axis": axe, "origin": [0, 0, 0]})
        out.append(p + np.array(f.get("translation", [0, 0, 0])) / 16)
    return np.vstack(out) if out else None

def quat(p, q):
    v, w = np.array(q[:3]), q[3]
    return p + 2 * np.cross(v, np.cross(v, p) + w * p)

nombres = lambda t: [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", t)]
def cadre(corps):
    """(modèle, largeur, hauteur) ou (modèle, raison)."""
    m = re.search(r'item_model":"wozorfoz:(\w+)"', corps)
    if not m: return None, "sans modèle"
    nom = m[1]
    if ANIMES.search(nom): return nom, "animé"
    if "billboard" in corps or 'item_display:"fixed"' not in corps or re.search(r"Rotation:\[[^,\]]*,(?!0f)", corps): return nom, "orientation variable"
    noms = [nom]
    if nom in VARIANTES: noms = [f[:-5] for f in os.listdir(f"{A}/items") if VARIANTES[nom].match(f[:-5])]
    P = [points(n) for n in noms]
    if any(p is None for p in P): return nom, "modèle non lu"
    p = np.vstack(P)
    if "transformation:" in corps:
        t = re.search(r"transformation:\{([^}]*)\}", corps)
        if not t: return nom, "matrice"
        g = {k: nombres(v) for k, v in re.findall(r"(\w+):\[([^\]]*)\]", t[1])}
        if len(g) != 4: return nom, "matrice"
        p = quat(quat(p, g["right_rotation"]) * g["scale"], g["left_rotation"]) + g["translation"]
    r, haut, bas = np.hypot(p[:, 0], p[:, 2]).max(), p[:, 1].max(), p[:, 1].min()
    if bas < -.52: return nom, f"pend de {-bas:.1f} bloc"
    return nom, round(2 * r + .3, 2), round(max(haut, 0) + .3, 2)

for d in ("bar", "drapeau", "nature", "reception"):
    ch = f"{RACINE}/datapacks/wz_{d}.zip"
    with zipfile.ZipFile(ch) as z: F = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    faits, sautes, n = {}, {}, 0
    for f in [f for f in F if f.endswith(".mcfunction") and not f.endswith("/optimiser.mcfunction")]:
        L = F[f].decode().split("\n")
        for i, l in enumerate(L):
            if "summon item_display" not in l: continue
            l = re.sub(r"width:[\d.]+f,height:[\d.]+f,(?=item_display:)", "", l)
            c = cadre(l[l.index("summon item_display"):])
            if len(c) == 2: sautes[c[0]] = c[1]
            else:
                a = faits.get(c[0], (0, 0)); faits[c[0]] = (max(a[0], c[1]), max(a[1], c[2])); n += 1
                l = l.replace('item_display:"', f'width:{c[1]}f,height:{c[2]}f,item_display:"', 1)
            L[i] = l
        F[f] = "\n".join(L).encode()
    if faits:
        O = ["# À lancer une fois près des décors déjà posés : ils ne sont plus dessinés quand ils sont hors champ"]
        O += [f'execute as @e[type=item_display,nbt={{item:{{components:{{"minecraft:item_model":"wozorfoz:{m}"}}}}}}] run data merge entity @s {{width:{w}f,height:{h}f}}'
              for k, (w, h) in sorted(faits.items()) if k not in sautes for m in ([k] if k not in VARIANTES else sorted(x[:-5] for x in os.listdir(f"{A}/items") if VARIANTES[k].match(x[:-5])))]
        O.append(f'tellraw @s {{"text":"Décors « wz_{d} » optimisés.","color":"gold"}}')
        F[f"data/wz_{d}/function/optimiser.mcfunction"] = ("\n".join(O) + "\n").encode()
        with zipfile.ZipFile(ch, "w", zipfile.ZIP_DEFLATED) as z:
            for k in sorted(F): z.writestr(k, F[k])
    print(f"\n## wz_{d} : {len(faits)} modèles cadrés, {n} commandes ; laissés : {sautes}\n  ", faits)
