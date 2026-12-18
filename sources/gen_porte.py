"""Porte scellée du Sanctuaire (3 × 4 blocs) en fragments.
python3 gen_porte.py <assets wozorfoz> <datapack wz_nature décompressé>"""
import sys, os, json, glob
import numpy as np
from PIL import Image
import modeles_couronne as mc
import modeles_sanctuaire as ms
import modeles_porte_fragments as mp

A, DP = sys.argv[1], sys.argv[2]
NS = "wozorfoz"
ms.textures(A)
CH = dict(ms.CHEMINS)
CH.update({"pierre_nue": "minecraft:block/blackstone", "pierre_dessus": "minecraft:block/blackstone_top",
           "poli": "minecraft:block/polished_blackstone", "brique": "minecraft:block/polished_blackstone_bricks",
           "cisele": "minecraft:block/chiseled_polished_blackstone", "braise": "sanctuaire/braise"})
# demi-échelle : le modèle est affiché à ×2 (une porte de 3 × 4 blocs ne tient pas dans les limites d'un modèle)
ECH = 10 / 3          # 5 blocs de large (au lieu de 3)
DISPLAY = {"fixed": {"rotation": [0, 0, 0], "translation": [round(-4 * ECH, 3), round(8 * ECH - 8, 3), round(4 * ECH, 3)],
                     "scale": [round(ECH, 4)] * 3},
           "gui": {"rotation": [0, 0, 0], "translation": [0, -4, 0], "scale": [0.5, 0.5, 0.5]}}


def ecrire(nom, elements):
    for e in elements:
        e["from"] = [round(v / 2, 3) for v in e["from"]]
        e["to"] = [round(v / 2, 3) for v in e["to"]]
        if "rotation" in e:
            e["rotation"]["origin"] = [round(v / 2, 3) for v in e["rotation"]["origin"]]
        for nomf, fd in e["faces"].items():
            if fd["texture"] == "#pierre_nue" and nomf in ("up", "down"):
                fd["texture"] = "#pierre_dessus"
        for v in e["from"] + e["to"]:
            assert -16 <= v <= 32, (nom, v)
        for fd in e["faces"].values():
            uv = fd.get("uv")
            assert uv and min(uv) >= 0 and max(uv) <= 16, (nom, uv)
    utilisees = {fd["texture"][1:] for e in elements for fd in e["faces"].values()}
    tx = {k: (CH[k] if CH[k].startswith("minecraft:") else f"{NS}:item/{CH[k]}") for k in utilisees}
    tx["particle"] = "minecraft:block/polished_blackstone_bricks"
    json.dump({"credit": "Empire Consulaire de Wozorfoz", "textures": tx, "elements": elements, "display": DISPLAY},
              open(f"{A}/models/item/nature/{nom}.json", "w"), indent=1)
    json.dump({"model": {"type": "minecraft:model", "model": f"{NS}:item/nature/{nom}"}},
              open(f"{A}/items/nature_{nom}.json", "w"), indent=1)
    return len(elements)


for f in glob.glob(f"{A}/models/item/nature/porte_*.json") + glob.glob(f"{A}/items/nature_porte_*.json"):
    os.remove(f)
n0 = ecrire("porte", mp.cadre() + mp.sceau_et_chaines())
n1 = ecrire("porte_lueur", mp.lueur())
n2 = ecrire("porte_sceau", mp.sceau())
n3 = ecrire("porte_flammes", mp.flammes())
frags = mp.vantaux()
dirs = []
c = np.array([24, 25, 8.0])
tot = 0
for k, (els, g) in enumerate(frags):
    tot += ecrire(f"porte_frag_{k + 1}", els)
    d = g - c
    d[2] = 0
    d = d / (np.linalg.norm(d) + 1e-6) * 0.45 + np.array([0, 0, -1.0])     # surtout vers l'avant : quelque chose pousse
    d = d / np.linalg.norm(d)
    dirs.append((int(round(-d[0] * 1000)), int(round(d[1] * 1000)), int(round(-d[2] * 1000))))
print("cadre", n0, "lueur", n1, "sceau", n2, "flammes", n3, "fragments", tot)

# ------------------------------------------------------------------ datapack
F = DP + "/data/wz_nature/function/"
ADV = DP + "/data/wz_nature/advancement/"
json.dump({"criteria": {"pose": {"trigger": "minecraft:placed_block", "conditions": {"location": [
    {"condition": "minecraft:match_tool", "predicate": {"items": "minecraft:barrier",
                                                      "components": {"minecraft:item_model": "wozorfoz:nature_porte"}}}]}}},
           "rewards": {"function": "wz_nature:pose_porte"}}, open(ADV + "pose_porte.json", "w"), indent=2)
for f in glob.glob(F + "porte_*.mcfunction"):
    os.remove(f)
fn = {}
fn["pose_porte"] = """advancement revoke @s only wz_nature:pose_porte
scoreboard players set #ray wz_nat 0
execute anchored eyes positioned ^ ^ ^ run function wz_nature:rayon_porte
"""
fn["rayon_porte"] = """execute if block ~ ~ ~ barrier align xyz unless entity @e[type=item_display,tag=wz_nat_animal,dx=0,dy=0,dz=0] run return run function wz_nature:habiller_porte
scoreboard players add #ray wz_nat 1
execute if score #ray wz_nat matches ..140 positioned ^ ^ ^0.05 run function wz_nature:rayon_porte
"""
h = "# (au coin du bloc barrière, au pied et au milieu de la porte) face au joueur ; 5 blocs de large, environ 7 de haut\n"
for (rng_, yaw) in (("-45..45", 180), ("45..135", -90), ("135..180", 0), ("-180..-135", 0), ("-135..-45", 90)):
    h += f"execute if entity @s[y_rotation={rng_}] positioned ~0.5 ~0.5 ~0.5 run function wz_nature:porte_creer {{yaw:{yaw}}}\n"
fn["habiller_porte"] = h
fn["porte_creer"] = """$summon item_display ~ ~ ~ {Tags:["wz_nat_animal","wz_nat_porte","wz_nat_neuf"],Rotation:[$(yaw)f,0f],item_display:"fixed",view_range:2f,item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:nature_porte"}}}
$function wz_nature:porte_parties {yaw:$(yaw)}
# mur invisible de 5 × 7 blocs
execute as @e[type=item_display,tag=wz_nat_neuf] at @s rotated as @s run function wz_nature:porte_mur {bloc:"barrier",si:"#wz_nature:traverse"}
tag @e[type=item_display,tag=wz_nat_neuf] remove wz_nat_neuf
"""
mur = ""
for dx in (-2, -1, 0, 1, 2):
    for dy in range(7):
        if dx == 0 and dy == 0:
            continue
        mur += f"$execute positioned ^{dx} ^{dy} ^ if block ~ ~ ~ $(si) run setblock ~ ~ ~ $(bloc)\n"
fn["porte_mur"] = mur
parts = """$summon item_display ~ ~ ~ {Tags:["wz_nat_autel_part","wz_nat_porte_lueur"],Rotation:[$(yaw)f,0f],item_display:"fixed",view_range:2f,brightness:{sky:15,block:15},item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:nature_porte_lueur"}}}
$summon item_display ~ ~ ~ {Tags:["wz_nat_autel_part","wz_nat_porte_sceau"],Rotation:[$(yaw)f,0f],item_display:"fixed",view_range:2f,brightness:{sky:6,block:6},item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:nature_porte_sceau"}}}
$summon item_display ~ ~ ~ {Tags:["wz_nat_autel_part","wz_nat_autel_flammes"],Rotation:[$(yaw)f,0f],item_display:"fixed",view_range:2f,brightness:{sky:15,block:15},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0f,0f,0f]},item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:nature_porte_flammes"}}}
"""
for k, (dx, dy, dz) in enumerate(dirs):
    parts += (f'$summon item_display ~ ~ ~ {{Tags:["wz_nat_autel_part","wz_nat_autel_frag","wz_nat_frag_neuf"],Rotation:[$(yaw)f,0f],'
              f'item_display:"fixed",view_range:2f,item:{{id:"minecraft:paper",count:1,components:{{"minecraft:item_model":"wozorfoz:nature_porte_frag_{k + 1}"}}}}}}\n')
    parts += (f"scoreboard players set @e[type=item_display,tag=wz_nat_frag_neuf] wz_nat_fx {dx}\n"
              f"scoreboard players set @e[type=item_display,tag=wz_nat_frag_neuf] wz_nat_fy {dy}\n"
              f"scoreboard players set @e[type=item_display,tag=wz_nat_frag_neuf] wz_nat_fz {dz}\n"
              f"scoreboard players set @e[type=item_display,tag=wz_nat_frag_neuf] wz_nat_fp {(k * 13) % 48}\n"
              f"tag @e[type=item_display,tag=wz_nat_frag_neuf] remove wz_nat_frag_neuf\n")
fn["porte_parties"] = parts
fn["porte_point"] = """# (en tant que porte) mêmes règles que l'autel ; le sceau bat comme un cœur ; quand le wendigo surgit, la pierre bombe vers l'avant
scoreboard players set #veut wz_nat 0
execute if score #embrase wz_nat matches 1.. run scoreboard players set #veut wz_nat 1
execute if score #nuit wz_nat matches 1 if entity @a[distance=..12,gamemode=!spectator] run scoreboard players set #veut wz_nat 1
execute if score #veut wz_nat matches 1 if entity @s[tag=!wz_nat_autel_on] run function wz_nature:autel_allumer
execute if score #veut wz_nat matches 0 if entity @s[tag=wz_nat_autel_on] run function wz_nature:autel_eteindre
execute unless entity @a[distance=..48] run return 0
execute if score #embrase wz_nat matches 1.. if predicate {condition:"minecraft:random_chance",chance:0.2} run playsound minecraft:block.chain.hit block @a[distance=..20] ~ ~1.5 ~ 1 0.5
execute if score #embrase wz_nat matches 1.. if predicate {condition:"minecraft:random_chance",chance:0.15} run playsound minecraft:block.deepslate.break block @a[distance=..20] ~ ~1.5 ~ 0.8 0.5
execute as @e[type=item_display,tag=wz_nat_autel_frag,distance=..0.3] run function wz_nature:autel_frag_ecart
execute store result entity @e[type=item_display,tag=wz_nat_porte_lueur,distance=..0.3,limit=1] brightness.block int 1 run scoreboard players get #lum wz_nat
execute store result entity @e[type=item_display,tag=wz_nat_porte_lueur,distance=..0.3,limit=1] brightness.sky int 1 run scoreboard players get #lum wz_nat
execute store result entity @e[type=item_display,tag=wz_nat_porte_sceau,distance=..0.3,limit=1] brightness.block int 1 run scoreboard players get #coeur wz_nat
execute store result entity @e[type=item_display,tag=wz_nat_porte_sceau,distance=..0.3,limit=1] brightness.sky int 1 run scoreboard players get #coeur wz_nat
"""
fn["porte_coeur"] = """# battement : boum-boum… silence (8 pas de 5 ticks = 2 s), plus fort quand le wendigo surgit
scoreboard players add #battement wz_nat 1
execute if score #battement wz_nat matches 8.. run scoreboard players set #battement wz_nat 0
scoreboard players set #coeur wz_nat 5
execute if score #battement wz_nat matches 0 run scoreboard players set #coeur wz_nat 13
execute if score #battement wz_nat matches 1 run scoreboard players set #coeur wz_nat 8
execute if score #battement wz_nat matches 2 run scoreboard players set #coeur wz_nat 11
execute if score #embrase wz_nat matches 1.. run scoreboard players add #coeur wz_nat 4
execute if score #coeur wz_nat matches 16.. run scoreboard players set #coeur wz_nat 15
"""
for k, v in fn.items():
    open(F + k + ".mcfunction", "w", encoding="utf-8").write(v)


def rep(f, a, b):
    s = open(F + f).read()
    if b in s:
        return
    assert a in s, (f, a)
    open(F + f, "w").write(s.replace(a, b, 1))


rep("encre_boucle.mcfunction", "execute as @e[type=item_display,tag=wz_nat_autel] at @s run function wz_nature:autel_point\n",
    "execute as @e[type=item_display,tag=wz_nat_autel] at @s run function wz_nature:autel_point\nfunction wz_nature:porte_coeur\nexecute as @e[type=item_display,tag=wz_nat_porte] at @s run function wz_nature:porte_point\n")
rep("retirer_ici.mcfunction", "execute if entity @s[tag=wz_nat_autel] run kill",
    "execute if entity @s[tag=wz_nat_porte] rotated as @s run function wz_nature:porte_mur {bloc:\"air\",si:\"barrier\"}\nexecute if entity @s[tag=wz_nat_porte] run kill @e[type=item_display,tag=wz_nat_autel_part,distance=..0.3]\nexecute if entity @s[tag=wz_nat_autel] run kill")
rep("tourner_ici.mcfunction", "execute if entity @s[tag=wz_nat_autel] run return",
    "execute if entity @s[tag=wz_nat_porte] run return run tellraw @a[distance=..6] {\"text\":\"La porte ne tourne pas : retire-la et repose-la face à toi.\",\"color\":\"dark_red\"}\nexecute if entity @s[tag=wz_nat_autel] run return")
o = open(F + "objets.mcfunction").read()
if "nature_porte" not in o:
    o += 'give @s barrier[item_model="wozorfoz:nature_porte",item_name={text:"Porte scellée du Sanctuaire",color:"dark_red"}] 1\n'
    open(F + "objets.mcfunction", "w").write(o)
print(len(fn), "fonctions")
