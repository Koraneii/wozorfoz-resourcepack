"""Intègre l'autel de Tinitro : modèles + textures (resource pack) et pose / vie (datapack wz_nature).
python3 gen_autel.py <assets wozorfoz> <datapack wz_nature décompressé>"""
import sys, os, json
from PIL import Image
import modeles_couronne as mc
import modeles_sanctuaire as ms

A, DP = sys.argv[1], sys.argv[2]
NS = "wozorfoz"
ms.textures(A)
ms.textures_autel()

CH = dict(ms.CHEMINS)
for k in ("pierre_nue", "fendue_a", "fendue_b", "fendue_c", "lueur_a", "lueur_b", "lueur_c", "halo_a", "halo_b", "halo_c", "paroi1_a", "paroi1_b", "paroi1_c", "paroi2_a", "paroi2_b", "paroi2_c", "sang_vif"):
    CH[k] = "sanctuaire/" + k
os.makedirs(f"{A}/textures/item/sanctuaire", exist_ok=True)
for k, chemin in CH.items():
    if chemin.startswith("sanctuaire/") and k in ms.T:
        Image.fromarray(ms.T[k]).save(f"{A}/textures/item/{chemin}.png")


def ecrire(nom, elements):
    # décalage d'un pixel vers -x : le modèle reste dans les limites (-16..32)
    for e in elements:
        e["from"][0] = round(e["from"][0] - 1, 3)
        e["to"][0] = round(e["to"][0] - 1, 3)
        if "rotation" in e:
            e["rotation"]["origin"][0] = round(e["rotation"]["origin"][0] - 1, 3)
    for e in elements:
        for v in e["from"] + e["to"]:
            assert -16 <= v <= 32, (nom, v)
        for fd in e["faces"].values():
            uv = fd.get("uv")
            assert uv and min(uv) >= 0 and max(uv) <= 16, (nom, uv)
    utilisees = {fd["texture"][1:] for e in elements for fd in e["faces"].values()}
    tx = {k: f"{NS}:item/{CH[k]}" for k in utilisees}
    tx["particle"] = f"{NS}:item/sanctuaire/pierre_nue"
    m = {"credit": "Empire Consulaire de Wozorfoz", "textures": tx, "elements": elements,
         "display": {"fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
                     "gui": {"rotation": [25, 45, 0], "translation": [0, 0, 0], "scale": [0.4, 0.4, 0.4]}}}
    json.dump(m, open(f"{A}/models/item/nature/{nom}.json", "w"), indent=1)
    json.dump({"model": {"type": "minecraft:model", "model": f"{NS}:item/nature/{nom}"}},
              open(f"{A}/items/nature_{nom}.json", "w"), indent=1)
    return len(elements)


print("autel", ecrire("autel", ms.autel_base()), "lueur", ecrire("autel_lueur", ms.autel_lueur()),
      "flammes", ecrire("autel_flammes", ms.autel_flammes()))

# ------------------------------------------------------------------ datapack
F = DP + "/data/wz_nature/function/"
ADV = DP + "/data/wz_nature/advancement/"
json.dump({"criteria": {"pose": {"trigger": "minecraft:placed_block", "conditions": {"location": [
    {"condition": "minecraft:match_tool", "predicate": {"items": "minecraft:barrier",
                                                      "components": {"minecraft:item_model": "wozorfoz:nature_autel"}}}]}}},
           "rewards": {"function": "wz_nature:pose_autel"}}, open(ADV + "pose_autel.json", "w"), indent=2)
fn = {}
fn["pose_autel"] = """advancement revoke @s only wz_nature:pose_autel
scoreboard players set #ray wz_nat 0
execute anchored eyes positioned ^ ^ ^ run function wz_nature:rayon_autel
"""
fn["rayon_autel"] = """execute if block ~ ~ ~ barrier align xyz unless entity @e[type=item_display,tag=wz_nat_animal,dx=0,dy=0,dz=0] run return run function wz_nature:habiller_autel
scoreboard players add #ray wz_nat 1
execute if score #ray wz_nat matches ..140 positioned ^ ^ ^0.05 run function wz_nature:rayon_autel
"""
h = "# (au coin du bloc barrière) autel de Tinitro, face au joueur ; il s'étend sur le bloc à sa droite\n"
for (rng_, yaw) in (("-45..45", 180), ("45..135", -90), ("135..180", 0), ("-180..-135", 0), ("-135..-45", 90)):
    h += f"execute if entity @s[y_rotation={rng_}] positioned ~0.5 ~0.5 ~0.5 run function wz_nature:autel_creer {{yaw:{yaw}}}\n"
fn["habiller_autel"] = h
fn["autel_creer"] = """$summon item_display ~ ~ ~ {Tags:["wz_nat_animal","wz_nat_autel","wz_nat_neuf"],Rotation:[$(yaw)f,0f],item_display:"fixed",view_range:1.5f,item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:nature_autel"}}}
$summon item_display ~ ~ ~ {Tags:["wz_nat_autel_part","wz_nat_autel_lueur"],Rotation:[$(yaw)f,0f],item_display:"fixed",view_range:1.5f,brightness:{sky:15,block:15},item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:nature_autel_lueur"}}}
$summon item_display ~ ~ ~ {Tags:["wz_nat_autel_part","wz_nat_autel_flammes"],Rotation:[$(yaw)f,0f],item_display:"fixed",view_range:1.5f,brightness:{sky:15,block:15},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0f,0f,0f]},item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:nature_autel_flammes"}}}
# second bloc de collision, à droite de l'autel
execute as @e[type=item_display,tag=wz_nat_neuf] at @s rotated as @s positioned ^-1 ^ ^ if block ~ ~ ~ #wz_nature:traverse run setblock ~ ~ ~ barrier
tag @e[type=item_display,tag=wz_nat_neuf] remove wz_nat_neuf
"""
fn["autel_point"] = """# (en tant qu'autel) les bougies s'allument seules la nuit à l'approche, et quand le wendigo surgit
scoreboard players set #veut wz_nat 0
execute if score #embrase wz_nat matches 1.. run scoreboard players set #veut wz_nat 1
execute if score #nuit wz_nat matches 1 if entity @a[distance=..10,gamemode=!spectator] run scoreboard players set #veut wz_nat 1
execute if score #veut wz_nat matches 1 if entity @s[tag=!wz_nat_autel_on] run function wz_nature:autel_allumer
execute if score #veut wz_nat matches 0 if entity @s[tag=wz_nat_autel_on] run function wz_nature:autel_eteindre
execute if entity @s[tag=wz_nat_autel_on] if predicate {condition:"minecraft:random_chance",chance:0.03} run playsound minecraft:ambient.soul_sand_valley.additions ambient @a[distance=..12] ~ ~0.5 ~ 0.7 0.6
execute if entity @s[tag=wz_nat_autel_on] if predicate {condition:"minecraft:random_chance",chance:0.04} run playsound minecraft:block.candle.ambient block @a[distance=..8] ~ ~1 ~ 0.8 0.8
"""
fn["autel_allumer"] = """tag @s add wz_nat_autel_on
execute as @e[type=item_display,tag=wz_nat_autel_flammes,distance=..0.3] run data merge entity @s {start_interpolation:0,interpolation_duration:6,transformation:{scale:[1f,1f,1f]}}
playsound minecraft:item.firecharge.use block @a[distance=..12] ~ ~1 ~ 0.25 0.5
playsound minecraft:ambient.soul_sand_valley.mood ambient @a[distance=..12] ~ ~0.5 ~ 0.5 0.7
"""
fn["autel_eteindre"] = """tag @s remove wz_nat_autel_on
execute as @e[type=item_display,tag=wz_nat_autel_flammes,distance=..0.3] run data merge entity @s {start_interpolation:0,interpolation_duration:8,transformation:{scale:[0f,0f,0f]}}
playsound minecraft:block.candle.extinguish block @a[distance=..10] ~ ~1 ~ 0.5 0.8
"""
for k, v in fn.items():
    open(F + k + ".mcfunction", "w", encoding="utf-8").write(v)


def rep(f, a, b):
    s = open(F + f).read()
    if b in s:
        return
    assert a in s, (f, a)
    open(F + f, "w").write(s.replace(a, b, 1))


# vie : la boucle de l'encre gère aussi les autels
rep("encre_boucle.mcfunction", "execute as @e[type=item_display,tag=wz_nat_encre] at @s run function wz_nature:encre_point\n",
    "execute as @e[type=item_display,tag=wz_nat_encre] at @s run function wz_nature:encre_point\nexecute as @e[type=item_display,tag=wz_nat_autel] at @s run function wz_nature:autel_point\n")
# retirer : parties et second bloc ; tourner : l'autel ne tourne pas (il occupe deux blocs)
rep("retirer_ici.mcfunction", "kill @s\n",
    "execute if entity @s[tag=wz_nat_autel] rotated as @s positioned ^-1 ^ ^ if block ~ ~ ~ barrier run setblock ~ ~ ~ air\n"
    "execute if entity @s[tag=wz_nat_autel] run kill @e[type=item_display,tag=wz_nat_autel_part,distance=..0.3]\nkill @s\n")
rep("tourner_ici.mcfunction", "tp @s ~ ~ ~ ~45 0\n",
    "execute if entity @s[tag=wz_nat_autel] run return run tellraw @a[distance=..6] {\"text\":\"L'autel ne tourne pas : retire-le et repose-le face à toi.\",\"color\":\"dark_red\"}\ntp @s ~ ~ ~ ~45 0\n")
rep("nettoyer.mcfunction", "tellraw @s", "execute as @e[type=item_display,tag=wz_nat_autel_part] at @s unless entity @e[type=item_display,tag=wz_nat_autel,distance=..0.3] run kill @s\ntellraw @s")
o = open(F + "objets.mcfunction").read()
if "nature_autel" not in o:
    o += 'give @s barrier[item_model="wozorfoz:nature_autel",item_name={text:"Autel de Tinitro",color:"dark_red"}] 2\n'
    open(F + "objets.mcfunction", "w").write(o)
print(len(fn), "fonctions")
