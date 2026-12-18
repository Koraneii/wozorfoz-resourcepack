"""Sceaux de Tinitro (Soleil voilé, version A1) : marques de sang et d'encre de l'ombre à poser sur les arbres et rochers.
python3 gen_sceaux.py <assets wozorfoz> <datapack wz_nature décompressé>"""
import sys, os, json, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

A, DP = sys.argv[1], sys.argv[2]
NS = "wozorfoz"
N = 64          # résolution des textures
SS = 4          # suréchantillonnage


def _trait(d, pts, w):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = 10
        for i in range(n):
            t = i / n
            x = x0 + (x1 - x0) * t + random.uniform(-0.6, 0.6) * SS
            y = y0 + (y1 - y0) * t + random.uniform(-0.6, 0.6) * SS
            r = w * (0.8 + 0.35 * random.random()) / 2
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)


def _arc(cx, cy, r, a0, a1, n=48):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def masque(graine, coulures=True):
    """Forme du sceau A1 tracée au doigt : cercle, voile, quatre rayons (+ coulures)."""
    random.seed(graine)
    M = N * SS
    im = Image.new("L", (M, M), 0)
    d = ImageDraw.Draw(im)
    c, r, w = M / 2, M * 0.25, M * 0.045
    _trait(d, _arc(c, c, r, 0, 360, 64), w)
    _trait(d, _arc(c + r * 0.3, c - r * 0.08, r * 0.86, 95, 265, 36), w * 0.92)
    for k in range(4):
        a = math.radians(k * 90 - 90)
        _trait(d, [(c + (r + M * 0.05) * math.cos(a), c + (r + M * 0.05) * math.sin(a)),
                   (c + (r + M * 0.19) * math.cos(a), c + (r + M * 0.19) * math.sin(a))], w * 0.95)
    if coulures:
        for _ in range(4):
            x = c + random.uniform(-r, r)
            y0 = c + random.uniform(0, r * 0.9)
            l = random.uniform(M * 0.05, M * 0.14)
            _trait(d, [(x, y0), (x + random.uniform(-1, 1) * SS, y0 + l)], w * 0.45)
            d.ellipse([x - w * 0.35, y0 + l - w * 0.2, x + w * 0.35, y0 + l + w * 0.5], fill=255)
    return im


def tex_sang(g):
    m = masque(g)
    a = np.array(m.resize((N, N), Image.LANCZOS), float) / 255
    rng = np.random.default_rng(g)
    out = np.zeros((N, N, 4), np.uint8)
    base = np.array([96, 8, 10], float) * (0.8 + 0.3 * rng.random((N, N)))[..., None]
    out[..., :3] = np.clip(base, 0, 255)
    out[..., 3] = np.where(a > 0.45, 235, 0)
    return out


def tex_encre(g, niveau):
    """niveau 0 : trace sèche presque invisible ; 1..4 : lueur sourde qui monte."""
    m = masque(g, coulures=False)
    a = np.array(m.resize((N, N), Image.LANCZOS), float) / 255
    coeur = a > 0.45
    out = np.zeros((N, N, 4), np.uint8)
    if niveau == 0:
        out[..., :3] = (34, 12, 12)
        out[..., 3] = np.where(coeur, 28, 0)
        return out
    k = niveau / 4
    halo = np.array(m.filter(ImageFilter.GaussianBlur(SS * 2.2)).resize((N, N), Image.LANCZOS), float) / 255
    col = np.zeros((N, N, 3))
    col[...] = (150, 22, 14)
    col[coeur] = np.array((60, 14, 12)) + (np.array((200, 50, 30)) - np.array((60, 14, 12))) * k
    out[..., :3] = col.astype(np.uint8)
    out[..., 3] = np.where(coeur, 70 + 150 * k, np.clip(halo * 110 * k, 0, 70)).astype(np.uint8)
    return out


def plan(tex):
    f = {"texture": "#s", "uv": [0, 0, 16, 16]}
    return {"credit": "Empire Consulaire de Wozorfoz",
            "textures": {"s": f"{NS}:item/nature/{tex}", "particle": f"{NS}:item/nature/{tex}"},
            "elements": [{"from": [0, 0, 8], "to": [16, 16, 8], "shade": False,
                          "faces": {"north": f, "south": dict(f, uv=[16, 0, 0, 16])}}],
            "display": {"fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
                        "gui": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]}}}


VARIANTES = 3
modeles = []
os.makedirs(f"{A}/textures/item/nature", exist_ok=True)
os.makedirs(f"{A}/models/item/nature", exist_ok=True)
for v in range(1, VARIANTES + 1):
    for nom, t in [(f"sceau_sang_{v}", tex_sang(100 + v))] + [(f"sceau_encre_{v}_{n}", tex_encre(200 + v, n)) for n in range(5)]:
        Image.fromarray(t).save(f"{A}/textures/item/nature/{nom}.png")
        json.dump(plan(nom), open(f"{A}/models/item/nature/{nom}.json", "w"), indent=1)
        json.dump({"model": {"type": "minecraft:model", "model": f"{NS}:item/nature/{nom}"}},
                  open(f"{A}/items/nature_{nom}.json", "w"), indent=1)
        modeles.append(nom)

# ------------------------------------------------------------------ datapack
F = DP + "/data/wz_nature/function/"
os.makedirs(DP + "/data/wz_nature/tags/block", exist_ok=True)
json.dump({"values": ["minecraft:air", "minecraft:cave_air", "minecraft:short_grass", "minecraft:tall_grass",
                      "minecraft:fern", "minecraft:large_fern", "minecraft:dead_bush", "minecraft:light",
                      "minecraft:structure_void", "minecraft:barrier", "minecraft:vine", "minecraft:snow",
                      "minecraft:glow_lichen", "minecraft:sculk_vein", "minecraft:water"]},
          open(DP + "/data/wz_nature/tags/block/traverse.json", "w"), indent=2)

fn = {}
fn["sceau_sang"] = """# Trace le sceau de Tinitro au sang sur le bloc que tu regardes (arbre, rocher, mur)
tag @s add wz_nat_traceur
scoreboard players set #ray wz_nat 0
scoreboard players set #genre wz_nat 1
execute anchored eyes positioned ^ ^ ^ run function wz_nature:sceau_rayon
tag @s remove wz_nat_traceur
"""
fn["sceau_encre"] = """# Trace le sceau à l'encre de l'ombre : presque invisible le jour, il s'éveille la nuit à l'approche et quand le wendigo surgit
tag @s add wz_nat_traceur
scoreboard players set #ray wz_nat 0
scoreboard players set #genre wz_nat 2
execute anchored eyes positioned ^ ^ ^ run function wz_nature:sceau_rayon
tag @s remove wz_nat_traceur
"""
fn["sceau_rayon"] = """execute unless block ~ ~ ~ #wz_nature:traverse positioned ^ ^ ^-0.03 run return run function wz_nature:sceau_tracer
scoreboard players add #ray wz_nat 1
execute if score #ray wz_nat matches ..80 positioned ^ ^ ^0.08 run function wz_nature:sceau_rayon
execute if score #ray wz_nat matches 81.. run tellraw @a[tag=wz_nat_traceur] {"text":"Regarde un bloc à moins de 6 blocs.","color":"red"}
"""
# orientation : face du bloc tournée vers le joueur (quatre directions)
summ = ""
for (rng_, yaw) in (("-45..45", 180), ("45..135", -90), ("135..180", 0), ("-180..-135", 0), ("-135..-45", 90)):
    summ += (f'execute if entity @p[tag=wz_nat_traceur,y_rotation={rng_}] run summon item_display ~ ~ ~ '
             f'{{Tags:["wz_nat_sceau","wz_nat_sceau_neuf"],Rotation:[{yaw}f,0f],item_display:"fixed",view_range:1.5f,'
             f'item:{{id:"minecraft:paper",count:1}}}}\n')
fn["sceau_tracer"] = summ + """execute store result score #v wz_nat run random value 1..3
execute as @e[type=item_display,tag=wz_nat_sceau_neuf] run function wz_nature:sceau_habiller
tag @e[type=item_display,tag=wz_nat_sceau_neuf] remove wz_nat_sceau_neuf
playsound minecraft:block.honey_block.place block @a[distance=..8] ~ ~ ~ 0.6 0.6
"""
hab = ""
for v in range(1, VARIANTES + 1):
    hab += (f'execute if score #genre wz_nat matches 1 if score #v wz_nat matches {v} run item replace entity @s contents with '
            f'paper[item_model="{NS}:nature_sceau_sang_{v}"]\n')
    hab += (f'execute if score #genre wz_nat matches 2 if score #v wz_nat matches {v} run item replace entity @s contents with '
            f'paper[item_model="{NS}:nature_sceau_encre_{v}_0"]\n')
fn["sceau_habiller"] = hab + """execute if score #genre wz_nat matches 2 run tag @s add wz_nat_encre
execute if score #genre wz_nat matches 2 run scoreboard players operation @s wz_nat_ev = #v wz_nat
execute if score #genre wz_nat matches 2 run scoreboard players set @s wz_nat_en 0
# taille et inclinaison au hasard : tracés à la main, jamais deux pareils
execute store result score #t wz_nat run random value 62..88
execute store result entity @s transformation.scale[0] float 0.01 run scoreboard players get #t wz_nat
execute store result entity @s transformation.scale[1] float 0.01 run scoreboard players get #t wz_nat
execute store result entity @s transformation.scale[2] float 0.01 run scoreboard players get #t wz_nat
execute store result entity @s transformation.left_rotation[2] float 0.001 run random value -100..100
data modify entity @s transformation.left_rotation[3] set value 1f
"""
fn["sceau_retirer"] = """kill @e[type=item_display,tag=wz_nat_sceau,distance=..4,sort=nearest,limit=1]
"""
# éveil / extinction de l'encre, en fondu (un niveau toutes les 5 ticks)
fn["encre_boucle"] = """# toutes les 5 ticks : l'encre luit la nuit près des vivants, ou partout quand le wendigo est là (#embrase)
schedule function wz_nature:encre_boucle 5t replace
execute if score #embrase wz_nat matches 1.. run scoreboard players remove #embrase wz_nat 1
execute store success score #nuit wz_nat if predicate {condition:"minecraft:time_check",value:{min:12500,max:23500},period:24000}
execute as @e[type=item_display,tag=wz_nat_encre] at @s run function wz_nature:encre_point
"""
fn["encre_point"] = """scoreboard players set #veut wz_nat 0
execute if score #embrase wz_nat matches 1.. run scoreboard players set #veut wz_nat 4
execute if score #nuit wz_nat matches 1 if entity @a[distance=..7,gamemode=!spectator] run scoreboard players set #veut wz_nat 4
execute if score @s wz_nat_en = #veut wz_nat run return 0
execute if score @s wz_nat_en matches 0 if score #veut wz_nat matches 4 if score #embrase wz_nat matches ..0 run playsound minecraft:block.sculk.charge ambient @a[distance=..10] ~ ~ ~ 0.25 0.55
execute if score @s wz_nat_en < #veut wz_nat run scoreboard players add @s wz_nat_en 1
execute if score @s wz_nat_en > #veut wz_nat run scoreboard players remove @s wz_nat_en 1
execute store result storage wz_nature:encre v int 1 run scoreboard players get @s wz_nat_ev
execute store result storage wz_nature:encre n int 1 run scoreboard players get @s wz_nat_en
function wz_nature:encre_niveau with storage wz_nature:encre
execute if score @s wz_nat_en matches 0 run return run data remove entity @s brightness
execute store result entity @s brightness.block int 3 run scoreboard players get @s wz_nat_en
execute store result entity @s brightness.sky int 3 run scoreboard players get @s wz_nat_en
"""
fn["encre_niveau"] = """$item replace entity @s contents with paper[item_model="wozorfoz:nature_sceau_encre_$(v)_$(n)"]
"""
fn["sceaux_embraser"] = """# tous les sceaux d'encre s'embrasent pendant une minute (ex. : la prophétie, au couronnement de l'héritier)
scoreboard players set #embrase wz_nat 120
execute as @e[type=item_display,tag=wz_nat_encre] at @s run playsound minecraft:entity.warden.heartbeat ambient @a[distance=..16] ~ ~ ~ 0.8 0.6
"""
for k, v in fn.items():
    open(F + k + ".mcfunction", "w", encoding="utf-8").write(v)


def rep(f, a, b):
    s = open(F + f).read()
    assert a in s, (f, a)
    open(F + f, "w").write(s.replace(a, b, 1))


s = open(F + "load.mcfunction").read()
if "encre_boucle" not in s:
    s += "# sceaux de Tinitro : éveil de l'encre\nschedule function wz_nature:encre_boucle 10t replace\n"
if "wz_nat_ev" not in s:
    s += "scoreboard objectives add wz_nat_ev dummy\nscoreboard objectives add wz_nat_en dummy\n"
    for v in range(1, VARIANTES + 1):
        s += f"scoreboard players set @e[type=item_display,tag=wz_nat_encre_{v}] wz_nat_ev {v}\n"
    s += "execute as @e[type=item_display,tag=wz_nat_encre] unless score @s wz_nat_en matches 0.. run scoreboard players set @s wz_nat_en 5\n"
    open(F + "load.mcfunction", "w").write(s)
# le wendigo embrase les sceaux tant qu'il est là (et 2 s après)
s = open(F + "wendigo_visible.mcfunction").read()
if "#embrase" not in s:
    open(F + "wendigo_visible.mcfunction", "w").write("scoreboard players set #embrase wz_nat 4\n" + s)
s = open(F + "wendigo_presage.mcfunction").read()
if "#embrase" not in s:
    rep("wendigo_presage.mcfunction", "tag @s remove wz_nat_wprep\n", "tag @s remove wz_nat_wprep\nscoreboard players set #embrase wz_nat 6\n")
print(len(modeles), "modèles,", len(fn), "fonctions")
