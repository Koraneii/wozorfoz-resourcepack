"""Barre de pole dance fonctionnelle (wz_reception) : modèle chromé + fonctions.
python3 gen_barre_danse.py <assets wozorfoz> <datapack wz_reception décompressé>"""
import sys, os, json
import numpy as np
from PIL import Image
A, DP = sys.argv[1], sys.argv[2]
F = DP + "/data/wz_reception/function/"
ADV = DP + "/data/wz_reception/advancement/"

# ---- texture chrome : bandes de reflets verticales
n = 16
x = np.arange(n)[None, :].repeat(n, 0)
v = 150 + 90 * np.exp(-((x - 5) ** 2) / 3.0) + 40 * np.exp(-((x - 11) ** 2) / 1.5) - 40 * np.exp(-((x - 14) ** 2) / 2)
c = np.zeros((n, n, 4), np.uint8)
c[..., 0] = np.clip(v, 0, 255); c[..., 1] = np.clip(v + 4, 0, 255); c[..., 2] = np.clip(v + 12, 0, 255); c[..., 3] = 255
os.makedirs(f"{A}/textures/item/reception", exist_ok=True)
Image.fromarray(c).save(f"{A}/textures/item/reception/chrome.png")
noir = np.zeros((n, n, 4), np.uint8); noir[..., :3] = 28; noir[..., 3] = 255
Image.fromarray(noir).save(f"{A}/textures/item/reception/socle_noir.png")

def box(f, t, tex, rot=None):
    faces = {}
    for d in ("north", "south", "east", "west", "up", "down"):
        faces[d] = {"uv": [0, 0, 16, 16], "texture": "#" + tex}
    e = {"from": f, "to": t, "faces": faces}
    if rot: e["rotation"] = rot
    return e

el = []
# socle (disque approché par deux carrés tournés), barre, platine de plafond
for a in (0, 45):
    r = {"angle": a, "axis": "y", "origin": [8, 0, 8]} if a else None
    el.append(box([4.2, 0, 4.2], [11.8, 0.5, 11.8], "noir", r))
    el.append(box([5.2, 0.5, 5.2], [10.8, 0.9, 10.8], "chrome", r))
    el.append(box([6, 31.4, 6], [10, 32, 10], "chrome", r))
for a in (0, 45):
    r = {"angle": a, "axis": "y", "origin": [8, 0, 8]} if a else None
    el.append(box([7.35, 0.9, 7.35], [8.65, 31.4, 8.65], "chrome", r))
m = {"textures": {"chrome": "wozorfoz:item/reception/chrome", "noir": "wozorfoz:item/reception/socle_noir",
                  "particle": "wozorfoz:item/reception/chrome"},
     "elements": el,
     "display": {"fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
                 "gui": {"rotation": [20, 30, 0], "translation": [0, 0, 0], "scale": [0.45, 0.45, 0.45]}}}
json.dump(m, open(f"{A}/models/item/barre_danse.json", "w"), indent=1)
json.dump({"model": {"type": "minecraft:model", "model": "wozorfoz:item/barre_danse"}}, open(f"{A}/items/barre_danse.json", "w"), indent=1)

fn = {}
json.dump({"criteria": {"pose": {"trigger": "minecraft:placed_block", "conditions": {"location": [
    {"condition": "minecraft:match_tool", "predicate": {"items": "minecraft:barrier",
                                                        "components": {"minecraft:item_model": "wozorfoz:barre_danse"}}}]}}},
           "rewards": {"function": "wz_reception:main_barre_danse"}}, open(ADV + "pose_barre_danse.json", "w"), indent=2)
json.dump({"criteria": {"clic": {"trigger": "minecraft:player_interacted_with_entity", "conditions": {"entity": [
    {"condition": "minecraft:entity_properties", "entity": "this",
     "predicate": {"type": "minecraft:interaction", "nbt": "{Tags:[\"wz_rec_barre\"]}"}}]}}},
           "rewards": {"function": "wz_reception:barre_clic"}}, open(ADV + "barre_clic.json", "w"), indent=2)
fn["main_barre_danse"] = ("advancement revoke @s only wz_reception:pose_barre_danse\n"
                          "scoreboard players set #ray wz_rec 0\n"
                          "execute anchored eyes positioned ^ ^ ^ run function wz_reception:rayon_barre_danse\n")
fn["rayon_barre_danse"] = ("execute if block ~ ~ ~ barrier align xyz unless entity @e[type=item_display,tag=wz_rec_obj,dx=0,dy=0,dz=0] run return run function wz_reception:habiller_barre_danse\n"
                           "scoreboard players add #ray wz_rec 1\n"
                           "execute if score #ray wz_rec matches ..140 positioned ^ ^ ^0.05 run function wz_reception:rayon_barre_danse\n")
fn["habiller_barre_danse"] = (
    "# barre de 3 blocs (modèle de 2 blocs agrandi ×1,5, pied au sol) ; on clique dessus pour danser\n"
    'summon item_display ~0.5 ~0.5 ~0.5 {Tags:["wz_rec_obj","wz_rec_barre_danse"],item_display:"fixed",view_range:3f,'
    'transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0.25f,0f],scale:[1.5f,1.5f,1.5f]},'
    'item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:barre_danse"}}}\n'
    'summon interaction ~0.5 ~ ~0.5 {width:0.6f,height:3.0f,response:1b,Tags:["wz_rec_barre","wz_rec_part"]}\n'
    "setblock ~ ~ ~ air\n")
fn["barre_clic"] = (
    "# (en tant que joueur) clic droit sur la barre : il s'y accroche et tourne autour ; accroupi pour descendre\n"
    "advancement revoke @s only wz_reception:barre_clic\n"
    "execute as @e[type=interaction,tag=wz_rec_barre,distance=..6] if data entity @s interaction run tag @s add wz_rec_barre_cliquee\n"
    "execute as @e[type=interaction,tag=wz_rec_barre_cliquee] run data remove entity @s interaction\n"
    "execute at @e[type=interaction,tag=wz_rec_barre_cliquee,limit=1] if entity @e[type=item_display,tag=wz_rec_danse_siege,distance=..1.5] run return run function wz_reception:barre_occupee\n"
    "execute at @e[type=interaction,tag=wz_rec_barre_cliquee,limit=1] run summon item_display ~ ~0.05 ~0.55 {Tags:[\"wz_rec_danse_siege\",\"wz_rec_danse_neuf\"],teleport_duration:2}\n"
    "execute store result score @e[type=item_display,tag=wz_rec_danse_neuf] wz_rec_dang run random value 0..359\n"
    "scoreboard players set @e[type=item_display,tag=wz_rec_danse_neuf] wz_rec_dh 0\n"
    "ride @s mount @e[type=item_display,tag=wz_rec_danse_neuf,limit=1]\n"
    "tag @e[type=item_display,tag=wz_rec_danse_neuf] remove wz_rec_danse_neuf\n"
    "tag @e[type=interaction] remove wz_rec_barre_cliquee\n"
    'title @s actionbar {"text":"Accroupis-toi pour descendre de la barre","color":"light_purple"}\n'
    "schedule function wz_reception:barre_boucle 1t replace\n")
fn["barre_occupee"] = ('tag @e[type=interaction] remove wz_rec_barre_cliquee\n'
                       'title @s actionbar {"text":"La barre est déjà occupée","color":"gray"}\n')
fn["barre_boucle"] = (
    "# (chaque tick) les danseurs tournent autour de leur barre en montant et descendant ; siège vide = supprimé\n"
    "execute as @e[type=item_display,tag=wz_rec_danse_siege] unless function wz_reception:barre_a_passager run kill @s\n"
    "execute as @e[type=item_display,tag=wz_rec_danse_siege] at @s run function wz_reception:barre_tourner\n"
    "execute if entity @e[type=item_display,tag=wz_rec_danse_siege,limit=1] run schedule function wz_reception:barre_boucle 1t replace\n")
fn["barre_a_passager"] = "execute on passengers if entity @s[type=player] run return 1\nreturn 0\n"
fn["barre_tourner"] = (
    "scoreboard players add @s wz_rec_dang 8\n"
    "execute if score @s wz_rec_dang matches 360.. run scoreboard players remove @s wz_rec_dang 360\n"
    "scoreboard players add @s wz_rec_dh 1\n"
    "execute if score @s wz_rec_dh matches 120.. run scoreboard players set @s wz_rec_dh 0\n"
    "# hauteur en triangle : du sol à 1,3 bloc et retour (6 s)\n"
    "scoreboard players operation #h wz_rec = @s wz_rec_dh\n"
    "scoreboard players remove #h wz_rec 60\n"
    "execute if score #h wz_rec matches ..-1 run scoreboard players operation #h wz_rec *= #moins1 wz_rec\n"
    "scoreboard players set #k wz_rec 60\n"
    "scoreboard players operation #k wz_rec -= #h wz_rec\n"
    "scoreboard players operation #k wz_rec *= #22 wz_rec\n"
    "scoreboard players remove #k wz_rec 450\n"
    "execute store result storage wz_reception:barre y double 0.001 run scoreboard players get #k wz_rec\n"
    "execute store result entity @s Rotation[0] float 1 run scoreboard players get @s wz_rec_dang\n"
    "execute at @e[type=item_display,tag=wz_rec_barre_danse,sort=nearest,limit=1] rotated as @s positioned ^ ^ ^0.55 run function wz_reception:barre_placer with storage wz_reception:barre\n")
fn["barre_placer"] = "$tp @s ~ ~$(y) ~ ~90 0\n"
fn["barre_danse_objet"] = ('give @s barrier[item_model="wozorfoz:barre_danse",item_name={text:"Barre de danse (3 blocs)",color:"light_purple"}] 2\n'
                           'tellraw @s {"text":"Pose la barrière au sol : la barre monte de 3 blocs. Clic droit dessus pour danser, accroupi pour descendre. Enlever : /function wz_reception:retirer","color":"light_purple"}\n')
for k, v in fn.items():
    open(F + k + ".mcfunction", "w", encoding="utf-8").write(v)
os.makedirs(DP + "/data/wz_reception/predicate", exist_ok=True)
json.dump({"condition": "minecraft:inverted", "term": {"condition": "minecraft:entity_properties", "entity": "this",
           "predicate": {"vehicle": {}}}}, open(DP + "/data/wz_reception/predicate/a_pied.json", "w"))
p = F + "load.mcfunction"
s = open(p, encoding="utf-8").read()
if "wz_rec_dang" not in s:
    s = s.rstrip("\n") + ("\nscoreboard objectives add wz_rec_dang dummy\nscoreboard objectives add wz_rec_dh dummy\n"
                          "scoreboard players set #moins1 wz_rec -1\nscoreboard players set #22 wz_rec 22\n"
                          "execute if entity @e[type=item_display,tag=wz_rec_danse_siege,limit=1] run schedule function wz_reception:barre_boucle 1t replace\n")
    open(p, "w", encoding="utf-8").write(s)
print("ok")
