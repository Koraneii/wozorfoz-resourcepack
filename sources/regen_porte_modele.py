"""Régénère seulement le modèle principal de la porte (cadre + sceau + chaînes), sans toucher aux fonctions."""
import sys, json
from PIL import Image
sys.argv = [sys.argv[0], sys.argv[1], "/dev/null"]
A = sys.argv[1]
import modeles_couronne as mc, modeles_sanctuaire as ms, modeles_porte_fragments as mp, chaines_porte as cp
NS = "wozorfoz"
ms.textures(A)
CH = dict(ms.CHEMINS)
CH.update({"pierre_nue": "minecraft:block/blackstone", "pierre_dessus": "minecraft:block/blackstone_top",
           "poli": "minecraft:block/polished_blackstone", "brique": "minecraft:block/polished_blackstone_bricks",
           "cisele": "minecraft:block/chiseled_polished_blackstone", "braise": "sanctuaire/braise",
           "fer_chaine": "sanctuaire/fer_chaine"})
Image.fromarray(cp.fer_chaine()).save(f"{A}/textures/item/sanctuaire/fer_chaine.png")
ancien = json.load(open(f"{A}/models/item/nature/porte.json"))
els = mp.cadre() + mp.sceau_et_chaines()
for e in els:
    e["from"] = [round(v / 2, 3) for v in e["from"]]
    e["to"] = [round(v / 2, 3) for v in e["to"]]
    if "rotation" in e:
        e["rotation"]["origin"] = [round(v / 2, 3) for v in e["rotation"]["origin"]]
    for nomf, fd in e["faces"].items():
        if fd["texture"] == "#pierre_nue" and nomf in ("up", "down"):
            fd["texture"] = "#pierre_dessus"
    for v in e["from"] + e["to"]:
        assert -16 <= v <= 32, v
    for fd in e["faces"].values():
        assert min(fd["uv"]) >= 0 and max(fd["uv"]) <= 16
utilisees = {fd["texture"][1:] for e in els for fd in e["faces"].values()}
tx = {k: (CH[k] if CH[k].startswith("minecraft:") else f"{NS}:item/{CH[k]}") for k in utilisees}
tx["particle"] = "minecraft:block/polished_blackstone_bricks"
json.dump({"credit": "Empire Consulaire de Wozorfoz", "textures": tx, "elements": els, "display": ancien["display"]},
          open(f"{A}/models/item/nature/porte.json", "w"), indent=1)
print(len(ancien["elements"]), "->", len(els), sorted(utilisees))
