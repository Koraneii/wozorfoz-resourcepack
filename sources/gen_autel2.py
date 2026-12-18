"""Autel en fragments (remplace l'autel à fissures peintes).
python3 gen_autel2.py <assets wozorfoz> <datapack wz_nature décompressé>"""
import sys, os, json, glob
import numpy as np
from PIL import Image
import modeles_couronne as mc
import modeles_sanctuaire as ms
import modeles_autel_fragments as mf

A, DP = sys.argv[1], sys.argv[2]
NS = "wozorfoz"
ms.textures(A)
ms.textures_autel()
y, x = np.mgrid[0:32, 0:32]
b = np.zeros((32, 32, 4), np.uint8)
v = 0.8 + 0.2 * np.sin(x / 3 + np.sin(y / 4))
b[..., 0] = np.clip(150 * v, 0, 255); b[..., 1] = np.clip(14 * v, 0, 255); b[..., 2] = np.clip(12 * v, 0, 255); b[..., 3] = 255
ms.T["braise"] = b

CH = dict(ms.CHEMINS)
for k in ("sang_vif", "braise"):
    CH[k] = "sanctuaire/" + k
CH["pierre_nue"] = "minecraft:block/blackstone"
CH["pierre_dessus"] = "minecraft:block/blackstone_top"
CH["poli"] = "minecraft:block/polished_blackstone"
for k in ("sang_vif", "braise"):
    Image.fromarray(ms.T[k]).save(f"{A}/textures/item/sanctuaire/{k}.png")
# anciennes pièces de l'autel à fissures peintes
for f in glob.glob(f"{A}/models/item/nature/autel_lueur.json") + glob.glob(f"{A}/items/nature_autel_lueur.json"):
    os.remove(f)
for k in ("fendue", "lueur", "halo", "paroi1", "paroi2"):
    for f in glob.glob(f"{A}/textures/item/sanctuaire/{k}_*.png"):
        os.remove(f)


def normaliser_uv(elements):
    for e in elements:
        for fd in e["faces"].values():
            uv = fd.get("uv")
            if uv is None:
                continue
            for i in (0, 2):
                pass
            # ramène chaque intervalle dans 0..16
            for (a, bb) in ((0, 2), (1, 3)):
                lo, hi = sorted((uv[a], uv[bb]))
                span = hi - lo
                lo = lo % 16
                if lo + span > 16:
                    lo = 16 - span
                if uv[a] <= uv[bb]:
                    uv[a], uv[bb] = round(lo, 3), round(lo + span, 3)
                else:
                    uv[bb], uv[a] = round(lo, 3), round(lo + span, 3)


def ecrire(nom, elements):
    for e in elements:
        e["from"][0] = round(e["from"][0] - 1, 3)
        e["to"][0] = round(e["to"][0] - 1, 3)
        if "rotation" in e:
            e["rotation"]["origin"][0] = round(e["rotation"]["origin"][0] - 1, 3)
    normaliser_uv(elements)
    for e in elements:
        for v in e["from"] + e["to"]:
            assert -16 <= v <= 32, (nom, v)
        for fd in e["faces"].values():
            uv = fd.get("uv")
            assert uv and min(uv) >= 0 and max(uv) <= 16, (nom, uv)
    # pierre : textures de la blackstone de Minecraft (dessus et dessous avec la face « top »)
    for e in elements:
        for nomf, fd in e["faces"].items():
            if fd["texture"] == "#pierre_nue" and nomf in ("up", "down"):
                fd["texture"] = "#pierre_dessus"
    utilisees = {fd["texture"][1:] for e in elements for fd in e["faces"].values()}
    tx = {k: (CH[k] if CH[k].startswith("minecraft:") else f"{NS}:item/{CH[k]}") for k in utilisees}
    tx["particle"] = "minecraft:block/blackstone"
    m = {"credit": "Empire Consulaire de Wozorfoz", "textures": tx, "elements": elements,
         "display": {"fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
                     "gui": {"rotation": [25, 45, 0], "translation": [0, 0, 0], "scale": [0.4, 0.4, 0.4]}}}
    json.dump(m, open(f"{A}/models/item/nature/{nom}.json", "w"), indent=1)
    json.dump({"model": {"type": "minecraft:model", "model": f"{NS}:item/nature/{nom}"}},
              open(f"{A}/items/nature_{nom}.json", "w"), indent=1)
    return len(elements)


n_socle = ecrire("autel", mf.socle_et_dessus())
n_coeur = ecrire("autel_coeur", mf.coeur())
n_fl = ecrire("autel_flammes", ms.autel_flammes())
frags = mf.fragments()
# le sceau, sur le fragment qui porte le milieu de la face avant
G, n, gr = mf.voxels()
k_avant = None
for dx in (0, 1, -1, 2, -2, 3, -3):
    for dy in (0, 1, -1, 2, -2):
        if k_avant is None and G[16 + dx, 8 + dy, 1] >= 0:
            k_avant = int(G[16 + dx, 8 + dy, 1])
dirs = []
c = np.array([16, 9, 8.0])
tot = 0
for k, (els, g) in enumerate(frags):
    if k == k_avant:
        mc.EL.clear()
        ms.plan_xy(16, 8.2, 0.93, 8.5, "sceau_encre")
        els = els + list(mc.EL)
    tot += ecrire(f"autel_frag_{k + 1}", els)
    d = g - c
    d = d / (np.linalg.norm(d) + 1e-6)
    # repère local de l'entité : le mode « fixed » retourne le modèle (x et z inversés)
    dirs.append((int(round(-d[0] * 1000)), int(round(d[1] * 1000)), int(round(-d[2] * 1000))))
print("socle", n_socle, "coeur", n_coeur, "flammes", n_fl, "fragments", tot, "sceau sur", k_avant)

# ------------------------------------------------------------------ datapack
F = DP + "/data/wz_nature/function/"
for f in glob.glob(F + "autel_*.mcfunction"):
    os.remove(f)
fn = {}
fn["autel_creer"] = """$summon item_display ~ ~ ~ {Tags:["wz_nat_animal","wz_nat_autel","wz_nat_neuf"],Rotation:[$(yaw)f,0f],item_display:"fixed",view_range:1.5f,item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:nature_autel"}}}
$function wz_nature:autel_parties {yaw:$(yaw)}
# second bloc de collision, à droite de l'autel
execute as @e[type=item_display,tag=wz_nat_neuf] at @s rotated as @s positioned ^-1 ^ ^ if block ~ ~ ~ #wz_nature:traverse run setblock ~ ~ ~ barrier
tag @e[type=item_display,tag=wz_nat_neuf] remove wz_nat_neuf
"""
parts = """$summon item_display ~ ~ ~ {Tags:["wz_nat_autel_part","wz_nat_autel_coeur"],Rotation:[$(yaw)f,0f],item_display:"fixed",view_range:1.5f,brightness:{sky:15,block:15},item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:nature_autel_coeur"}}}
$summon item_display ~ ~ ~ {Tags:["wz_nat_autel_part","wz_nat_autel_flammes"],Rotation:[$(yaw)f,0f],item_display:"fixed",view_range:1.5f,brightness:{sky:15,block:15},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0f,0f,0f]},item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:nature_autel_flammes"}}}
"""
for k, (dx, dy, dz) in enumerate(dirs):
    parts += (f'$summon item_display ~ ~ ~ {{Tags:["wz_nat_autel_part","wz_nat_autel_frag","wz_nat_frag_neuf"],Rotation:[$(yaw)f,0f],'
              f'item_display:"fixed",view_range:1.5f,item:{{id:"minecraft:paper",count:1,components:{{"minecraft:item_model":"wozorfoz:nature_autel_frag_{k + 1}"}}}}}}\n')
    parts += (f"scoreboard players set @e[type=item_display,tag=wz_nat_frag_neuf] wz_nat_fx {dx}\n"
              f"scoreboard players set @e[type=item_display,tag=wz_nat_frag_neuf] wz_nat_fy {dy}\n"
              f"scoreboard players set @e[type=item_display,tag=wz_nat_frag_neuf] wz_nat_fz {dz}\n"
              f"scoreboard players set @e[type=item_display,tag=wz_nat_frag_neuf] wz_nat_fp {(k * 11) % 48}\n"
              f"tag @e[type=item_display,tag=wz_nat_frag_neuf] remove wz_nat_frag_neuf\n")
fn["autel_parties"] = parts
fn["autel_completer"] = """# (en tant qu'autel posé avant les fragments) remplace l'ancienne lueur par les fragments
kill @e[type=item_display,tag=wz_nat_autel_part,distance=..0.3]
execute store result storage wz_nature:autel yaw int 1 run data get entity @s Rotation[0]
function wz_nature:autel_parties with storage wz_nature:autel
"""
fn["autel_point"] = """# (en tant qu'autel) bougies la nuit à l'approche ; fragments qui respirent ; écartés quand le wendigo surgit
scoreboard players set #veut wz_nat 0
execute if score #embrase wz_nat matches 1.. run scoreboard players set #veut wz_nat 1
execute if score #nuit wz_nat matches 1 if entity @a[distance=..10,gamemode=!spectator] run scoreboard players set #veut wz_nat 1
execute if score #veut wz_nat matches 1 if entity @s[tag=!wz_nat_autel_on] run function wz_nature:autel_allumer
execute if score #veut wz_nat matches 0 if entity @s[tag=wz_nat_autel_on] run function wz_nature:autel_eteindre
execute if entity @s[tag=wz_nat_autel_on] if predicate {condition:"minecraft:random_chance",chance:0.03} run playsound minecraft:ambient.soul_sand_valley.additions ambient @a[distance=..12] ~ ~0.5 ~ 0.7 0.6
execute if entity @s[tag=wz_nat_autel_on] if predicate {condition:"minecraft:random_chance",chance:0.04} run playsound minecraft:block.candle.ambient block @a[distance=..8] ~ ~1 ~ 0.8 0.8
# respiration (seulement si quelqu'un est assez près pour la voir)
execute unless entity @a[distance=..40] run return 0
execute if score #embrase wz_nat matches 1.. if predicate {condition:"minecraft:random_chance",chance:0.15} run playsound minecraft:block.deepslate.break block @a[distance=..16] ~ ~0.5 ~ 0.6 0.5
execute as @e[type=item_display,tag=wz_nat_autel_frag,distance=..0.3] run function wz_nature:autel_frag_ecart
execute store result entity @e[type=item_display,tag=wz_nat_autel_coeur,distance=..0.3,limit=1] brightness.block int 1 run scoreboard players get #lum wz_nat
execute store result entity @e[type=item_display,tag=wz_nat_autel_coeur,distance=..0.3,limit=1] brightness.sky int 1 run scoreboard players get #lum wz_nat
"""
fn["autel_frag_ecart"] = """# chaque fragment respire à son rythme (phase décalée) ; translation = direction × amplitude (millièmes de bloc)
scoreboard players operation #ph wz_nat = #souffle wz_nat
scoreboard players operation #ph wz_nat += @s wz_nat_fp
scoreboard players operation #ph wz_nat %= #48 wz_nat
execute if score #ph wz_nat matches 24.. run scoreboard players operation #ph wz_nat *= #-1 wz_nat
execute if score #ph wz_nat matches ..-1 run scoreboard players add #ph wz_nat 48
scoreboard players operation #a wz_nat = #ph wz_nat
execute if score #embrase wz_nat matches 1.. run scoreboard players set #a wz_nat 85
scoreboard players operation #t wz_nat = @s wz_nat_fx
scoreboard players operation #t wz_nat *= #a wz_nat
execute store result entity @s transformation.translation[0] float 0.000001 run scoreboard players get #t wz_nat
scoreboard players operation #t wz_nat = @s wz_nat_fy
scoreboard players operation #t wz_nat *= #a wz_nat
execute store result entity @s transformation.translation[1] float 0.000001 run scoreboard players get #t wz_nat
scoreboard players operation #t wz_nat = @s wz_nat_fz
scoreboard players operation #t wz_nat *= #a wz_nat
execute store result entity @s transformation.translation[2] float 0.000001 run scoreboard players get #t wz_nat
data merge entity @s {start_interpolation:0,interpolation_duration:6}
"""
fn["autel_souffle"] = """# horloge commune de la respiration : 48 pas de 5 ticks = 12 s ; lumière du cœur 9 → 14
scoreboard players add #souffle wz_nat 1
execute if score #souffle wz_nat matches 48.. run scoreboard players set #souffle wz_nat 0
scoreboard players operation #lum wz_nat = #souffle wz_nat
execute if score #lum wz_nat matches 24.. run scoreboard players operation #lum wz_nat *= #-1 wz_nat
execute if score #lum wz_nat matches ..-1 run scoreboard players add #lum wz_nat 48
scoreboard players operation #lum wz_nat /= #5 wz_nat
scoreboard players add #lum wz_nat 9
execute if score #embrase wz_nat matches 1.. run scoreboard players set #lum wz_nat 15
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


rep("encre_boucle.mcfunction", "execute as @e[type=item_display,tag=wz_nat_autel] at @s run function wz_nature:autel_point\n",
    "function wz_nature:autel_souffle\nexecute as @e[type=item_display,tag=wz_nat_autel] at @s run function wz_nature:autel_point\n")
s = open(F + "load.mcfunction").read()
if "wz_nat_fx" not in s:
    s += ("# autel en fragments\nscoreboard objectives add wz_nat_fx dummy\nscoreboard objectives add wz_nat_fy dummy\n"
          "scoreboard objectives add wz_nat_fz dummy\nscoreboard players set #3 wz_nat 3\n"
          "execute as @e[type=item_display,tag=wz_nat_autel] at @s unless entity @e[type=item_display,tag=wz_nat_autel_frag,distance=..0.3] run function wz_nature:autel_completer\n")
    open(F + "load.mcfunction", "w").write(s)
s = open(F + "load.mcfunction").read()
if "wz_nat_fp" not in s:
    s += ("scoreboard objectives add wz_nat_fp dummy\nscoreboard players set #48 wz_nat 48\nscoreboard players set #5 wz_nat 5\nscoreboard players set #-1 wz_nat -1\n"
          "# version 2 (14 fragments, respiration désynchronisée) : on refait les fragments des autels déjà posés\n"
          "execute unless score #autel_v wz_nat matches 2.. as @e[type=item_display,tag=wz_nat_autel] at @s run function wz_nature:autel_completer\n"
          "scoreboard players set #autel_v wz_nat 2\n")
    open(F + "load.mcfunction", "w").write(s)
print(len(fn), "fonctions")
