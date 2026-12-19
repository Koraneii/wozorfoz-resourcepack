"""Décor de l'antre du wendigo : resource pack + fonctions du datapack wz_nature.
python3 gen_grotte.py <assets wozorfoz> <datapack wz_nature décompressé>"""
import sys, os, json, math
import numpy as np
from PIL import Image
import modeles_grotte as mg
import modeles_oree as mo

A, DP = sys.argv[1], sys.argv[2]
NS = "wozorfoz"
F = DP + "/data/wz_nature/function/"
ADV = DP + "/data/wz_nature/advancement/"
mg.generer_textures()
mg.T["panneau"] = mo.panneau_texture()
for _n, _f in mo.MODELES.items():
    mg.MODELES["oree_" + _n] = _f

# ------------------------------------------------------------------ resource pack
os.makedirs(f"{A}/textures/item/grotte", exist_ok=True)
os.makedirs(f"{A}/models/item/grotte", exist_ok=True)
for n, t in mg.T.items():
    Image.fromarray(t).save(f"{A}/textures/item/grotte/{n}.png")
    if n in mg.EMI:
        s = t.copy()
        s[..., 3] = mg.EMI[n]
        Image.fromarray(s).save(f"{A}/textures/item/grotte/{n}_s.png")


def chemin(tex):
    if tex in mo.VANILLA:
        return mo.VANILLA[tex]
    if tex in mg.EXTERNES:
        return f"{NS}:item/{mg.EXTERNES[tex]}"
    return f"{NS}:item/grotte/{tex}"


def verifier(nom, els):
    for e in els:
        for v in e["from"] + e["to"]:
            assert -16 <= v <= 32, (nom, e)
        for a, b in zip(e["from"], e["to"]):
            assert a <= b, (nom, e)
        r = e.get("rotation")
        if r:
            assert r["angle"] in (-45, -22.5, 0, 22.5, 45), (nom, r)
        for fd in e["faces"].values():
            for u in fd["uv"]:
                assert 0 <= u <= 16, (nom, fd)


SUSPENDUS = ("carcasse_suspendue", "quartier_suspendu")
for nom, fab in mg.MODELES.items():
    els = fab()
    # bornes : une racine peut déborder d'un rien sous -16
    for e in els:
        e["from"][1] = max(e["from"][1], -16)
    verifier(nom, els)
    texs = sorted({fd["texture"][1:] for e in els for fd in e["faces"].values()})
    gui = {"rotation": [30, 225, 0], "translation": [0, 0, 0], "scale": [0.55, 0.55, 0.55]}
    if nom.startswith("racines") or nom in SUSPENDUS:
        gui = {"rotation": [20, 225, 0], "translation": [0, 3, 0], "scale": [0.36, 0.36, 0.36]}
    m = {"credit": "Empire Consulaire de Wozorfoz",
         "textures": dict({t: chemin(t) for t in texs}, particle=chemin(texs[0])),
         "elements": els,
         "display": {"fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
                     "gui": gui, "ground": {"scale": [0.3, 0.3, 0.3]}}}
    json.dump(m, open(f"{A}/models/item/grotte/{nom}.json", "w"), indent=1)
    json.dump({"model": {"type": "minecraft:model", "model": f"{NS}:item/grotte/{nom}"}},
              open(f"{A}/items/grotte_{nom}.json", "w"), indent=1)

for nom in mg.MARQUES:
    f = {"texture": "#s", "uv": [0, 0, 16, 16]}
    m = {"credit": "Empire Consulaire de Wozorfoz",
         "textures": {"s": f"{NS}:item/grotte/{nom}", "particle": f"{NS}:item/grotte/{nom}"},
         "elements": [{"from": [0, 0, 8], "to": [16, 16, 8], "shade": False,
                       "faces": {"north": f, "south": dict(f, uv=[16, 0, 0, 16])}}],
         "display": {"fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]}}}
    json.dump(m, open(f"{A}/models/item/grotte/{nom}.json", "w"), indent=1)
    json.dump({"model": {"type": "minecraft:model", "model": f"{NS}:item/grotte/{nom}"}},
              open(f"{A}/items/grotte_{nom}.json", "w"), indent=1)

# ------------------------------------------------------------------ datapack : objets à poser
fn = {}
NOMS = {"racines_1": "Racines pendantes (sous la voûte)", "racines_2": "Racines pendantes, touffue (sous la voûte)",
        "champignons_1": "Touffe de mycènes blafardes", "champignons_2": "Champignons blafards",
        "champignons_paroi": "Champignons en console (contre une paroi)",
        "restes_voyageur": "Restes d'un voyageur", "restes_soldat": "Restes d'un soldat",
        "carcasse_suspendue": "Carcasse suspendue (sous la voûte)", "quartier_suspendu": "Quartier de viande suspendu (sous la voûte)",
        "carcasse_repas": "Carcasse entamée (posée d'office devant le wendigo)"}
NOMS.update({"oree_" + k: v for k, v in mo.NOMS.items()})
for nom in mg.MODELES:
    im = f"{NS}:grotte_{nom}"
    json.dump({"criteria": {"pose": {"trigger": "minecraft:placed_block", "conditions": {"location": [
        {"condition": "minecraft:match_tool", "predicate": {"items": "minecraft:barrier",
                                                            "components": {"minecraft:item_model": im}}}]}}},
               "rewards": {"function": f"wz_nature:pose_grotte_{nom}"}},
              open(f"{ADV}pose_grotte_{nom}.json", "w"), indent=2)
    fn[f"pose_grotte_{nom}"] = (f"advancement revoke @s only wz_nature:pose_grotte_{nom}\n"
                                "scoreboard players set #ray wz_nat 0\n"
                                f"execute anchored eyes positioned ^ ^ ^ run function wz_nature:rayon_grotte_{nom}\n")
    fn[f"rayon_grotte_{nom}"] = (
        "execute if block ~ ~ ~ barrier align xyz unless entity @e[type=item_display,tag=wz_nat_animal,dx=0,dy=0,dz=0] "
        f"run return run function wz_nature:habiller_grotte_{nom}\n"
        "scoreboard players add #ray wz_nat 1\n"
        f"execute if score #ray wz_nat matches ..140 positioned ^ ^ ^0.05 run function wz_nature:rayon_grotte_{nom}\n")
    lum = (',brightness:{sky:3,block:6}' if nom == "champignons_paroi" else
           ',brightness:{sky:5,block:10}' if nom.startswith("champignons") else "")
    tags = '"wz_nat_animal","wz_nat_grotte","wz_nat_neuf"' + (',"wz_nat_balance"' if nom in SUSPENDUS else "")
    h = (f'summon item_display ~0.5 ~0.5 ~0.5 {{Tags:[{tags}],item_display:"fixed",view_range:1.2f{lum},'
         f'item:{{id:"minecraft:paper",count:1,components:{{"minecraft:item_model":"{im}"}}}}}}\n')
    if nom.startswith("oree_"):
        # face au joueur qui la pose (sans arrondi : on peut l'orienter librement)
        h += ("execute store result score #lacet wz_nat run data get entity @s Rotation[0]\n"
              "scoreboard players add #lacet wz_nat 180\n"
              "execute as @e[type=item_display,tag=wz_nat_neuf] store result entity @s Rotation[0] float 1 run scoreboard players get #lacet wz_nat\n")
    elif nom == "champignons_paroi":
        # dos contre la paroi : tourné vers le joueur, au quart de tour près
        h += ("execute store result score #lacet wz_nat run data get entity @s Rotation[0]\n"
              "scoreboard players add #lacet wz_nat 225\n"
              "scoreboard players operation #lacet wz_nat /= #90 wz_nat\n"
              "scoreboard players operation #lacet wz_nat *= #90 wz_nat\n"
              "execute as @e[type=item_display,tag=wz_nat_neuf] store result entity @s Rotation[0] float 1 run scoreboard players get #lacet wz_nat\n")
    else:
        h += "execute as @e[type=item_display,tag=wz_nat_neuf] store result entity @s Rotation[0] float 1 run random value 0..359\n"
    if nom in SUSPENDUS:
        h += "execute as @e[type=item_display,tag=wz_nat_neuf] store result score @s wz_nat_bp run random value 0..15\n"
    h += "tag @e[type=item_display,tag=wz_nat_neuf] remove wz_nat_neuf\n"
    fn[f"habiller_grotte_{nom}"] = h

fn["oree_objets"] = "".join(
    f'give @s barrier[item_model="{NS}:grotte_{n}",item_name={{text:"{NOMS[n]}",color:"gold"}}] 4\n' for n in mg.MODELES if n.startswith("oree_")) + (
    'tellraw @s [{"text":"Orée du chemin interdit : ","color":"gold","bold":true},{"text":"pose la barrière au sol en regardant le chemin (l\'objet te fait face). '
    'Sentinelle qui avertit : regarde-la de près et /function wz_nature:garde_foret ; seuil (2e avertissement) : /function wz_nature:garde_seuil ; '
    'présages : /function wz_nature:oree_poser. Enlever : /function wz_nature:retirer.","color":"gray","bold":false}]\n')
fn["grotte_objets"] = "".join(
    f'give @s barrier[item_model="{NS}:grotte_{n}",item_name={{text:"{NOMS[n]}",color:"dark_red"}}] 8\n' for n in mg.MODELES if not n.startswith("oree_")) + (
    'tellraw @s [{"text":"Antre : ","color":"dark_red","bold":true},{"text":"pose la barrière là où va l\'objet (sous la voûte pour les racines et les carcasses, '
    'devant la paroi pour les champignons en console). Griffures : /function wz_nature:griffes — sang : /function wz_nature:sang (en regardant la paroi ou le sol). '
    'Ambiance sonore : /function wz_nature:antre_ambiance_poser. Tourner/enlever : /function wz_nature:tourner, /function wz_nature:retirer ; une marque : /function wz_nature:sceau_retirer.","color":"gray","bold":false}]\n')

# ------------------------------------------------------------------ balancement des carcasses
# 16 poses ; pivot au crochet (0,5 bloc au-dessus du centre) : translation = q - R·q
K = 16
for k in range(K):
    t = 2 * math.pi * k / K
    ax, az = math.radians(5.5) * math.sin(t), math.radians(2.5) * math.cos(t)
    qx = (math.sin(ax / 2), 0, 0, math.cos(ax / 2))
    qz = (0, 0, math.sin(az / 2), math.cos(az / 2))
    x1, y1, z1, w1 = qx
    x2, y2, z2, w2 = qz
    q = (w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
         w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2)
    X, Y, Z, W = q
    # R·(0,0.5,0) = 0.5 × 2e colonne de la matrice de rotation
    ry = (2 * (X * Y - Z * W), 1 - 2 * (X * X + Z * Z), 2 * (Y * Z + X * W))
    tr = [-0.5 * ry[0], 0.5 - 0.5 * ry[1], -0.5 * ry[2]]
    f4 = lambda v: f"{v:.5f}f"
    fn[f"balance_{k}"] = (f"data merge entity @s {{start_interpolation:0,interpolation_duration:21,transformation:"
                          f"{{left_rotation:[{','.join(map(f4, q))}],translation:[{','.join(map(f4, tr))}]}}}}\n")
fn["balance"] = ("# (carcasse suspendue, toutes les secondes) : elle se balance lentement au bout de son crochet\n"
                 "scoreboard players add @s wz_nat_bp 1\n"
                 f"execute if score @s wz_nat_bp matches {K}.. run scoreboard players set @s wz_nat_bp 0\n"
                 "execute store result storage wz_nature:balance k int 1 run scoreboard players get @s wz_nat_bp\n"
                 "function wz_nature:balance_pose with storage wz_nature:balance\n"
                 "execute if score @s wz_nat_bp matches 0 if predicate {condition:\"minecraft:random_chance\",chance:0.5} "
                 "run playsound minecraft:block.chain.step ambient @a[distance=..12] ~ ~0.5 ~ 0.35 0.5\n")
fn["balance_pose"] = "$function wz_nature:balance_$(k)\n"

# ------------------------------------------------------------------ griffures et sang (même visée que les sceaux)
fn["griffes"] = ("# Laisse des griffures du wendigo sur la paroi (ou le sol) que tu regardes\n"
                 "tag @s add wz_nat_traceur\nscoreboard players set #ray wz_nat 0\nscoreboard players set #genre wz_nat 3\n"
                 "execute anchored eyes positioned ^ ^ ^ run function wz_nature:sceau_rayon\ntag @s remove wz_nat_traceur\n")
fn["sang"] = ("# Trace de sang sur la paroi (traînée, main, éclaboussure) ou flaque au sol, là où tu regardes\n"
              "tag @s add wz_nat_traceur\nscoreboard players set #ray wz_nat 0\nscoreboard players set #genre wz_nat 4\n"
              "execute anchored eyes positioned ^ ^ ^ run function wz_nature:sceau_rayon\ntag @s remove wz_nat_traceur\n")
mh = "tag @s add wz_nat_marque\n"
for v in (1, 2, 3):
    mh += (f'execute if score #genre wz_nat matches 3 if score #v wz_nat matches {v} run item replace entity @s contents with paper[item_model="{NS}:grotte_griffes_{v}"]\n'
           f'execute if score #genre wz_nat matches 4 if score #v wz_nat matches {v} if score #py wz_nat matches 1.. run item replace entity @s contents with paper[item_model="{NS}:grotte_sang_sol_{v}"]\n'
           f'execute if score #genre wz_nat matches 4 if score #v wz_nat matches {v} unless score #py wz_nat matches 1.. run item replace entity @s contents with paper[item_model="{NS}:grotte_sang_mur_{v}"]\n')
mh += ("execute if score #genre wz_nat matches 3 store result score #t wz_nat run random value 95..140\n"
       "execute if score #genre wz_nat matches 4 store result score #t wz_nat run random value 75..125\n"
       "execute store result entity @s transformation.scale[0] float 0.01 run scoreboard players get #t wz_nat\n"
       "execute store result entity @s transformation.scale[1] float 0.01 run scoreboard players get #t wz_nat\n"
       "execute store result entity @s transformation.scale[2] float 0.01 run scoreboard players get #t wz_nat\n"
       "# légère inclinaison : une traînée reste à peu près verticale, une flaque tourne librement\n"
       "execute unless score #py wz_nat matches 1.. store result entity @s transformation.left_rotation[2] float 0.001 run random value -120..120\n"
       "execute if score #py wz_nat matches 1.. store result entity @s transformation.left_rotation[2] float 0.001 run random value -700..700\n"
       "data modify entity @s transformation.left_rotation[3] set value 1f\n")
mh = mh.replace("tag @s add wz_nat_marque\n", "tag @s add wz_nat_marque\n"
                "execute if score #genre wz_nat matches 5.. run return run function wz_nature:inscription_habiller\n", 1)
fn["marque_habiller"] = mh
fn["inscription_habiller"] = (
    'execute if score #genre wz_nat matches 5 run item replace entity @s contents with paper[item_model="wozorfoz:grotte_inscription_gravee"]\n'
    'execute if score #genre wz_nat matches 6 run item replace entity @s contents with paper[item_model="wozorfoz:grotte_inscription_sang"]\n'
    "data merge entity @s {transformation:{scale:[1.15f,1.15f,1.15f]}}\n"
    "execute store result entity @s transformation.left_rotation[2] float 0.001 run random value -60..60\n"
    "data modify entity @s transformation.left_rotation[3] set value 1f\n")
for nom, g, quoi in (("inscription", 5, "gravé dans la pierre"), ("inscription_sang", 6, "tracé au sang")):
    fn[nom] = (f"# « NE COURS PAS », {quoi} par une ancienne victime, sur la paroi que tu regardes\n"
               f"tag @s add wz_nat_traceur\nscoreboard players set #ray wz_nat 0\nscoreboard players set #genre wz_nat {g}\n"
               "execute anchored eyes positioned ^ ^ ^ run function wz_nature:sceau_rayon\ntag @s remove wz_nat_traceur\n")

# ------------------------------------------------------------------ prévenir le prisonnier : ne pas courir
fn["antre_avertir"] = (
    "# (prisonnier, 4 s après son réveil) une voix éteinte lui souffle la règle\n"
    "title @s times 10 70 30\n"
    'title @s subtitle {"text":"« Ne cours pas… Il dort, mais il entend tout. »","color":"dark_red","italic":true}\n'
    'title @s title {"text":""}\n'
    "playsound minecraft:entity.vex.ambient player @s ~ ~ ~ 0.5 0.5\n")
fn["antre_bruit_signal"] = (
    "# (prisonnier éveillé, toutes les 5 ticks) jauge de ce que le wendigo entend, cœur qui cogne\n"
    "scoreboard players operation #j wz_nat = @s wz_nat_bruit\n"
    "scoreboard players operation #j wz_nat *= #10 wz_nat\n"
    "scoreboard players operation #j wz_nat /= #140 wz_nat\n"
    "execute if score #j wz_nat matches 11.. run scoreboard players set #j wz_nat 10\n"
    "scoreboard players set #cours wz_nat 0\n"
    "execute if score @s wz_nat_course matches 1.. run scoreboard players set #cours wz_nat 1\n"
    "execute if score @s wz_nat_saut matches 1.. run scoreboard players set #cours wz_nat 1\n"
    + "".join(f"execute if score #j wz_nat matches {j} run function wz_nature:antre_jauge_{j}\n" for j in range(11))
    + "execute if score @s wz_nat_bruit matches 35.. if predicate {condition:\"minecraft:random_chance\",chance:0.35} run playsound minecraft:entity.warden.heartbeat player @s ~ ~ ~ 0.7 1.3\n")
for j in range(11):
    col = "gray" if j <= 3 else "gold" if j <= 4 else "red" if j <= 8 else "dark_red"
    etat = ("Il mâche…" if j <= 2 else "Il mâche plus lentement…" if j <= 4 else "Il a cessé de mâcher…" if j <= 7
            else "Il relève la tête…" if j <= 9 else "Il se retourne !")
    plein, vide = "■" * j, "■" * (10 - j)
    base = ('[{"text":"' + etat + '  ","color":"' + col + '","italic":true},'
            '{"text":"' + plein + '","color":"' + col + '","italic":false},{"text":"' + vide + '","color":"dark_gray","italic":false}')
    fn[f"antre_jauge_{j}"] = (
        "execute if score #cours wz_nat matches 0 run title @s actionbar " + base + "]\n"
        "execute if score #cours wz_nat matches 1 run title @s actionbar " + base +
        ',{"text":"   ne cours pas !","color":"dark_red","italic":true,"bold":true}]\n')

# ------------------------------------------------------------------ ambiance sonore de l'antre
fn["antre_ambiance_poser"] = ("# Pose un point d'ambiance de l'antre ici (gouttes, os, souffle, grattements) ; il s'entend à ~20 blocs\n"
                              "summon marker ~ ~1 ~ {Tags:[\"wz_nat_amb_antre\"]}\n"
                              "tellraw @s {\"text\":\"Point d'ambiance de l'antre posé. Enlever le plus proche : /function wz_nature:antre_ambiance_retirer\",\"color\":\"dark_red\"}\n")
fn["antre_ambiance_retirer"] = ("kill @e[type=marker,tag=wz_nat_amb_antre,distance=..8,sort=nearest,limit=1]\n"
                                "tellraw @s {\"text\":\"Point d'ambiance de l'antre retiré.\",\"color\":\"gray\"}\n")
SONS = [  # (son, volume, hauteur, décalage)
    ("block.pointed_dripstone.drip_water", 1.0, 1.0, "~2 ~2 ~-3"),
    ("block.pointed_dripstone.drip_water", 1.0, 0.8, "~-4 ~3 ~1"),
    ("block.pointed_dripstone.drip_water_into_cauldron", 0.8, 0.7, "~1 ~1 ~4"),
    ("block.pointed_dripstone.drip_water", 0.9, 1.2, "~-1 ~2 ~-5"),
    ("entity.skeleton.step", 0.6, 0.6, "~5 ~ ~2"),
    ("block.bone_block.break", 0.45, 0.5, "~-6 ~ ~-2"),
    ("entity.warden.sniff", 0.4, 0.6, "~-8 ~ ~6"),
    ("entity.hoglin.ambient", 0.25, 0.5, "~9 ~ ~-7"),
    ("block.grindstone.use", 0.2, 0.5, "~-9 ~1 ~-4"),
    ("block.gravel.fall", 0.6, 0.6, "~6 ~4 ~5"),
    ("ambient.cave", 0.7, 1.0, "~ ~ ~"),
    ("entity.generic.eat", 0.3, 0.5, "~-7 ~ ~8"),
]
ap = ("# (point d'ambiance de l'antre, toutes les secondes) : un son au hasard, de temps en temps\n"
      "execute unless predicate {condition:\"minecraft:random_chance\",chance:0.35} run return 0\n"
      f"execute store result score #s wz_nat run random value 1..{len(SONS)}\n")
for i, (s, vol, p, off) in enumerate(SONS, 1):
    ap += f"execute if score #s wz_nat matches {i} positioned {off} run playsound minecraft:{s} ambient @a[distance=..22] ~ ~ ~ {vol} {p}\n"
fn["antre_ambiance_point"] = ap

for k, v in fn.items():
    open(F + k + ".mcfunction", "w", encoding="utf-8").write(v)


# ------------------------------------------------------------------ branchements dans l'existant
def rep(f, a, b):
    p = F + f + ".mcfunction"
    s = open(p, encoding="utf-8").read()
    if b in s:
        return
    assert a in s, (f, a)
    open(p, "w", encoding="utf-8").write(s.replace(a, b, 1))


rep("sceau_habiller", "execute if score #genre wz_nat matches 1 if score #v wz_nat matches 1",
    "execute if score #genre wz_nat matches 3.. run return run function wz_nature:marque_habiller\n"
    "execute if score #genre wz_nat matches 1 if score #v wz_nat matches 1")
rep("boucle", "execute as @e[type=marker,tag=wz_nat_antre_souffle]",
    "execute as @e[type=item_display,tag=wz_nat_balance] at @s if entity @a[distance=..32] run function wz_nature:balance\n"
    "execute as @e[type=marker,tag=wz_nat_amb_antre] at @s if entity @a[distance=..24] run function wz_nature:antre_ambiance_point\n"
    "execute as @e[type=marker,tag=wz_nat_antre_souffle]")
rep("antre_tenir", "scoreboard players add @s wz_nat_at 1\n",
    "scoreboard players add @s wz_nat_at 1\n"
    "execute if score @s wz_nat_at matches 16 run function wz_nature:antre_avertir\n"
    "function wz_nature:antre_bruit_signal\n")
rep("load", "# antre du wendigo\n", "# antre du wendigo\nscoreboard objectives add wz_nat_bp dummy\nscoreboard players set #90 wz_nat 90\nscoreboard players set #10 wz_nat 10\nscoreboard players set #140 wz_nat 140\n")
rep("antre_montrer", "tellraw @s {\"text\":\"Antre : vert",
    "execute as @e[type=marker,tag=wz_nat_amb_antre] at @s run particle minecraft:dust{color:[1.0,0.55,0.1],scale:2} ~ ~0.5 ~ 0.2 0.4 0.2 0 20 force @a\n"
    "tellraw @s {\"text\":\"Antre : orange = ambiance sonore, vert")
print("ok", len(fn), "fonctions")
