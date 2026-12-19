"""Compatibilité 1.21.11+ / 26.x : textures d'objets et de blocs dans deux atlas séparés.
Un modèle de bloc ne peut utiliser que l'atlas des blocs (dossier textures/block) ; un modèle d'objet
doit prendre toutes ses textures dans un seul atlas. Pour chaque modèle fautif, les textures « item/ »
sont copiées en « block/ » (avec leurs .mcmeta et cartes _s/_n) et le modèle pointe vers les copies.
Sans effet en 1.21.9 (un seul atlas). Idempotent. Usage : python3 atlas_26.py <dossier pack>"""
import sys, os, json, glob, shutil

P = sys.argv[1].rstrip("/")


def chemin_tex(ref):
    ns, _, p = ref.partition(":") if ":" in ref else ("minecraft", "", ref)
    return ns, p


def resoudre(textures, v, prof=0):
    while isinstance(v, str) and v.startswith("#") and prof < 10:
        v = textures.get(v[1:], v)
        prof += 1
    return v


def copier(ns, p):
    src = f"{P}/assets/{ns}/textures/{p}.png"
    nouveau = "block/" + p[len("item/"):]
    dst = f"{P}/assets/{ns}/textures/{nouveau}.png"
    if not os.path.exists(src):
        return None
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for suf in (".png", ".png.mcmeta", "_s.png", "_n.png", "_s.png.mcmeta", "_n.png.mcmeta"):
        a = src[:-4] + suf
        if os.path.exists(a):
            shutil.copyfile(a, dst[:-4] + suf)
    return f"{ns}:{nouveau}"


def parents(m, ns_m):
    """textures héritées des modèles parents du pack (pour connaître l'atlas réellement utilisé)."""
    tex = {}
    par = m.get("parent")
    prof = 0
    while par and prof < 8:
        ns, _, p = par.partition(":") if ":" in par else ("minecraft", "", par)
        f = f"{P}/assets/{ns}/models/{p}.json"
        if not os.path.exists(f):
            break
        pm = json.load(open(f))
        for k, v in pm.get("textures", {}).items():
            tex.setdefault(k, v)
        par = pm.get("parent")
        prof += 1
    return tex


changes = 0
for f in glob.glob(f"{P}/assets/*/models/**/*.json", recursive=True):
    ns_m = f.split("/assets/")[1].split("/")[0]
    rel = f.split("/models/")[1]
    m = json.load(open(f))
    tex = m.get("textures")
    if not tex:
        continue
    tout = dict(parents(m, ns_m))
    tout.update(tex)
    utilisees = {}
    for k, v in tout.items():
        r = resoudre(tout, v)
        if isinstance(r, str) and not r.startswith("#"):
            utilisees[k] = r
    atlas = {k: ("item" if chemin_tex(r)[1].startswith("item/") else "block" if chemin_tex(r)[1].startswith("block/") else "autre")
             for k, r in utilisees.items()}
    modele_de_bloc = rel.startswith("block/")
    mixte = "item" in atlas.values() and "block" in atlas.values()
    if not (mixte or (modele_de_bloc and "item" in atlas.values())):
        continue
    for k, r in utilisees.items():
        if k not in tex or atlas[k] != "item":
            continue
        ns, p = chemin_tex(r)
        n = copier(ns, p)
        if n:
            tex[k] = n
            changes += 1
    json.dump(m, open(f, "w"), indent=1, ensure_ascii=False)
    print("corrigé :", f.split("/assets/")[1])
print(changes, "références de textures déplacées vers l'atlas des blocs")
