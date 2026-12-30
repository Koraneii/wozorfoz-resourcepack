"""Vitrines du musée : présentoir à objet (1 x 1 x 2) et présentoir à armure (1,5 x 1 x 3).
Génère les modèles, la texture de verre et le datapack wz_vitrine. Usage : python3 sources/gen_vitrines.py"""
import json, os, zipfile
import numpy as np
from PIL import Image

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = RACINE + "/pack/assets/wozorfoz"

# ---------------------------------------------------------------- texture de verre
# presque vide : seuls les reflets existent, pour ne jamais masquer l'objet placé derrière
os.makedirs(A + "/textures/item/vitrine", exist_ok=True)
v = np.zeros((64, 64, 4), np.uint8)
for y in range(64):
    for x in range(64):
        d = x + y
        if 22 <= d < 27 and 3 < y < 22 or 30 <= d < 32 and 4 < y < 26 or 104 <= d < 107 and 44 < y < 61:
            v[y, x] = (235, 245, 250, 50)
Image.fromarray(v).save(A + "/textures/item/vitrine/verre.png")

T = {k: f"wozorfoz:item/scene/{k}" for k in ("velours", "bois_noble", "noir", "or", "lampe")}
T.update(verre="wozorfoz:item/vitrine/verre", particle="wozorfoz:item/scene/noir")


def boite(a, b, tex, faces="north south east west up down", uv=None):
    r = lambda n: max(0, min(16, round(n, 3)))
    dx, dy, dz = (b[i] - a[i] for i in range(3))
    U = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}
    return {"from": [round(n, 3) for n in a], "to": [round(n, 3) for n in b],
            "faces": {f: {"uv": uv or [0, 0, r(U[f][0]), r(U[f][1])], "texture": "#" + tex} for f in faces.split()}}


def vitrine(x0, x1, z0, z1, socle, haut, verre_h, cartel):
    """x0..z1 : emprise ; socle : hauteur du velours ; verre_h : bas du bandeau supérieur ; haut : sommet."""
    E = []
    B = lambda d, y0, y1, t, f="north south east west up down": E.append(boite((x0 + d, y0, z0 + d), (x1 - d, y1, z1 - d), t, f))
    # socle mouluré
    B(0.0, 0, 1.2, "noir"); B(0.5, 1.2, 1.8, "bois_noble"); B(1.1, 1.8, socle - 1.6, "bois_noble", "north south east west")
    B(0.6, socle - 1.6, socle - 1.1, "bois_noble"); B(0.1, socle - 1.1, socle, "noir"); B(0.3, socle, socle + 0.25, "or")
    # montants d'angle du socle : relief sur les quatre faces
    if socle > 8:
        for x in (x0 + 0.7, x1 - 2.3):
            for z in (z0 + 0.7, z1 - 2.3):
                E.append(boite((x, 1.8, z), (x + 1.6, socle - 1.6, z + 1.6), "bois_noble", "north south east west"))
    B(1.1, socle + 0.25, socle + 0.6, "velours", "north south east west up")
    # verre : quatre panneaux, reflets sur la face extérieure seulement
    y0, y1, e = socle + 0.25, verre_h, 0.55
    P = [0, 0, 16, 16]
    for z, f in ((z0 + e, "north"), (z1 - e, "south")):
        E.append(boite((x0 + e, y0, z), (x1 - e, y1, z), "verre", f, P))
    for x, f in ((x0 + e, "west"), (x1 - e, "east")):
        E.append(boite((x, y0, z0 + e), (x, y1, z1 - e), "verre", f, P))
    # arêtes fines
    for x in (x0 + 0.35, x1 - 0.75):
        for z in (z0 + 0.35, z1 - 0.75):
            E.append(boite((x, y0, z), (x + 0.4, y1, z + 0.4), "noir", "north south east west"))
    # bandeau supérieur et réglettes d'éclairage
    B(0.3, y1, y1 + 0.25, "or"); B(0.1, y1 + 0.25, haut - 0.6, "noir"); B(0.9, haut - 0.6, haut, "noir")
    for z in (z0 + 1.2, z1 - 1.8):
        E.append(boite((x0 + 1.6, y1 - 0.25, z), (x1 - 1.6, y1, z + 0.6), "lampe", "north south east west down"))
    # cartel, face au public (sud du modèle)
    cx0, cx1, cy0, cy1, cz = cartel
    E.append(boite((cx0 - 0.3, cy0 - 0.3, cz), (cx1 + 0.3, cy1 + 0.3, cz + 0.2), "or", "south east west up down"))
    E.append(boite((cx0, cy0, cz + 0.2), (cx1, cy1, cz + 0.35), "noir", "south east west up down"))
    return E


def modele(nom, E, gui, ty):
    aff = {"fixed": {"rotation": [0, 180, 0], "scale": [1, 1, 1]},  # le jeu retourne les affichages de 180°
           "gui": {"rotation": [25, 225 - 180, 0], "translation": [0, ty, 0], "scale": [gui] * 3},
           "ground": {"translation": [0, 1, 0], "scale": [0.25] * 3},
           "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 0, 0], "scale": [0.25] * 3},
           "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 0, 0], "scale": [0.25] * 3}}
    os.makedirs(A + "/models/item/musee", exist_ok=True)
    json.dump({"textures": T, "elements": E, "display": aff}, open(f"{A}/models/item/musee/{nom}.json", "w"), indent=1)
    json.dump({"model": {"type": "minecraft:model", "model": f"wozorfoz:item/musee/{nom}"}},
              open(f"{A}/items/{nom}.json", "w"), indent=1)


OBJ = vitrine(0.5, 15.5, 0.5, 15.5, 14, 31, 29.2, (3, 13, 7, 10.8, 14.4))
ARM = vitrine(-4, 20, 0, 16, 7, 48, 46, (-1, 17, 2.4, 4.9, 14.9))
# bloc de 3 de haut : le modèle est centré sur le bloc du milieu
for e in ARM:
    for c in ("from", "to"):
        e[c][1] = round(e[c][1] - 16, 3)
modele("vitrine_objet", OBJ, 0.46, -3.4)
modele("vitrine_armure", ARM, 0.31, 0)

# ---------------------------------------------------------------- datapack
N = "wz_vitrine"
F = {}
ID = {"objet": "Présentoir à objet", "armure": "Présentoir à armure"}
BAR = lambda k: f'minecraft:barrier[minecraft:item_model="wozorfoz:vitrine_{k}"]'
OBJET = lambda k, n: ('{id:"minecraft:barrier",count:%d,components:{"minecraft:item_model":"wozorfoz:vitrine_%s","minecraft:item_name":{text:"%s",color:"gold"}}}' % (n, k, ID[k]))
MOI = "@p[tag=wz_vt_moi]"
LA = lambda typ, *t: f"@e[type={typ},{','.join('tag=' + q for q in ('wz_vt_la',) + t)},limit=1]"
CONTENU, CARTEL, MANNEQUIN = LA("item_display", "wz_vt_contenu"), LA("text_display"), LA("armor_stand")
LIBRE = "@e[type=text_display,tag=wz_vt_la,tag=!wz_vt_fixe,limit=1]"
DIRE = lambda qui, t, c="gray": f"title {qui} actionbar " + json.dumps({"text": t, "color": c}, ensure_ascii=False)
NOMC = '"minecraft:custom_name"'

F["load"] = f"""scoreboard objectives add wz_vt dummy
scoreboard objectives add wz_vt_id dummy
advancement revoke @a only {N}:pose_objet
advancement revoke @a only {N}:utilise_objet
advancement revoke @a only {N}:pose_armure
advancement revoke @a only {N}:utilise_armure
advancement revoke @a only {N}:clic_droit
advancement revoke @a only {N}:clic_gauche"""

for k in ID:
    H = 2 if k == "objet" else 3
    F[f"main_{k}"] = f"""advancement revoke @s only {N}:pose_{k}
advancement revoke @s only {N}:utilise_{k}
# les deux déclencheurs peuvent partir pour une même pose : on n'en traite qu'un
execute store result score #heure wz_vt run time query gametime
execute if score @s wz_vt = #heure wz_vt run return 0
scoreboard players operation @s wz_vt = #heure wz_vt
scoreboard players set #rayon wz_vt 0
execute anchored eyes positioned ^ ^ ^ run function {N}:rayon_{k}"""
    F[f"rayon_{k}"] = f"""execute if block ~ ~ ~ minecraft:barrier align xyz run return run function {N}:trouve_{k}
scoreboard players add #rayon wz_vt 1
execute if score #rayon wz_vt matches ..140 positioned ^ ^ ^0.05 run function {N}:rayon_{k}"""
    libre = " ".join(f"if block ~ ~{y} ~ #minecraft:air" for y in range(1, H))
    F[f"trouve_{k}"] = f"""# au coin du bloc barrière ; on ne touche pas à une barrière déjà habillée
execute if entity @e[type=item_display,dx=0,dy=0,dz=0] run return 0
execute positioned ~ ~-1 ~ if entity @e[type=item_display,tag=wz_vt_meuble,dx=0,dy=2,dz=0] run return 0
execute positioned ~ ~-2 ~ if entity @e[type=item_display,tag=wz_vt_meuble,tag=wz_vt_tapis,dx=0,dy=3,dz=0] run return 0
execute store success score #libre wz_vt {libre}
execute if score #libre wz_vt matches 0 run return run function {N}:refuse_{k}
{'setblock ~ ~1 ~ minecraft:barrier' if H == 2 else 'setblock ~ ~1 ~ minecraft:light[level=13]' + chr(10) + 'setblock ~ ~2 ~ minecraft:barrier'}
scoreboard players add #suivant wz_vt_id 1
execute if block ~ ~-1 ~ #minecraft:wool_carpets positioned ~0.5 ~-0.9375 ~0.5 run function {N}:oriente_{k}
execute if block ~ ~-1 ~ #minecraft:wool_carpets run tag @e[tag=wz_vt_neuf] add wz_vt_tapis
execute unless block ~ ~-1 ~ #minecraft:wool_carpets positioned ~0.5 ~ ~0.5 run function {N}:oriente_{k}
scoreboard players operation @e[tag=wz_vt_neuf] wz_vt_id = #suivant wz_vt_id
tag @e[tag=wz_vt_neuf] remove wz_vt_neuf
playsound minecraft:block.glass.place block @a[distance=..16] ~ ~ ~ 1 0.9
{DIRE('@s', 'Clic droit avec ' + ("l'objet à exposer" if k == 'objet' else "chaque pièce de la tenue"), 'gold')}"""
    F[f"refuse_{k}"] = f"""setblock ~ ~ ~ minecraft:air
execute unless entity @s[gamemode=creative] run give @s {BAR(k)[:-1]},minecraft:item_name={{text:"{ID[k]}",color:"gold"}}] 1
{DIRE('@s', f'Il faut {H} blocs de haut libres', 'red')}"""
    # le public est du côté du poseur : la vitrine se tourne vers lui
    F[f"oriente_{k}"] = "\n".join(f"execute if entity @s[y_rotation={p}] rotated {r} 0 run function {N}:monte_{k}"
                                  for p, r in (("-45..45", 180), ("45.001..135", -90), ("135.001..-135.001", 0), ("-135..-45.001", 90)))
    TX = 'billboard:"fixed",alignment:"center",background:0,shadow:0b,text:"",brightness:{sky:15,block:15}'
    tr = lambda s, y=0: "transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,%sf,0f],scale:[%sf,%sf,%sf]}" % (y, s, s, s)
    meuble = f'summon item_display ~ ~{0.5 if k == "objet" else 1.5} ~ {{Tags:["wz_vt","wz_vt_neuf","wz_vt_meuble"],item_display:"fixed",view_range:2f,width:2f,height:3.2f,{tr(1.0)},item:{{id:"minecraft:paper",count:1,components:{{"minecraft:item_model":"wozorfoz:vitrine_{k}"}}}}}}'
    if k == "objet":
        F["monte_objet"] = f"""{meuble}
summon item_display ~ ~1.35 ~ {{Tags:["wz_vt","wz_vt_neuf","wz_vt_contenu"],item_display:"fixed",view_range:1.5f,brightness:{{sky:15,block:15}},{tr(0.75)}}}
summon text_display ^ ^0.445 ^0.436 {{Tags:["wz_vt","wz_vt_neuf","wz_vt_cartel"],view_range:0.4f,line_width:96,{TX},{tr(0.25)}}}
summon interaction ~ ~ ~ {{Tags:["wz_vt","wz_vt_neuf","wz_vt_zone","wz_vt_objet"],width:1.04f,height:2.02f,response:1b}}
execute as @e[tag=wz_vt_neuf] run rotate @s ~ ~"""
    else:
        F["monte_armure"] = f"""{meuble}
summon armor_stand ~ ~0.475 ~ {{Tags:["wz_vt","wz_vt_neuf","wz_vt_mannequin"],NoBasePlate:1b,NoGravity:1b,Invulnerable:1b,Silent:1b,DisabledSlots:4144896}}
summon text_display ^ ^0.155 ^0.462 {{Tags:["wz_vt","wz_vt_neuf","wz_vt_cartel"],view_range:0.4f,line_width:170,{TX},{tr(0.25)}}}
summon interaction ~ ~ ~ {{Tags:["wz_vt","wz_vt_neuf","wz_vt_zone","wz_vt_armure"],width:1.52f,height:3.02f,response:1b}}
execute as @e[tag=wz_vt_neuf] run rotate @s ~ ~
scoreboard players set @e[tag=wz_vt_neuf,type=armor_stand] wz_vt 0"""

# --- reconnaître la vitrine cliquée, puis agir. Les visiteurs ne peuvent rien prendre ni changer.
for sens, rel, champ in (("droit", "target", "interaction"), ("gauche", "attacker", "attack")):
    F[f"clic_{sens}"] = f"""advancement revoke @s only {N}:clic_{sens}
tag @e[tag=wz_vt_la] remove wz_vt_la
tag @a remove wz_vt_moi
tag @s add wz_vt_moi
scoreboard players set #vise wz_vt_id 0
execute as @e[type=interaction,tag=wz_vt_zone,distance=..12] unless score @s wz_vt_id matches 1.. at @s run function {N}:adopter
execute as @e[type=interaction,tag=wz_vt_zone,distance=..12] run function {N}:reconnait_{sens}
execute if score #vise wz_vt_id matches 1.. as @e[tag=wz_vt,distance=..14] if score @s wz_vt_id = #vise wz_vt_id run tag @s add wz_vt_la
execute if entity @s[gamemode=creative] run function {N}:agir_{sens}
execute if entity @s[gamemode=!creative,tag=wz_conservateur] run function {N}:agir_{sens}
tag @e[tag=wz_vt_la] remove wz_vt_la
tag @s remove wz_vt_moi"""
    F[f"reconnait_{sens}"] = f"""scoreboard players set #moi wz_vt 0
execute on {rel} if entity @s[tag=wz_vt_moi] run scoreboard players set #moi wz_vt 1
execute if score #moi wz_vt matches 0 run return 0
scoreboard players operation #vise wz_vt_id = @s wz_vt_id
data remove entity @s {champ}"""
F["agir_droit"] = f"""# une vitrine en main ne se range pas dans une vitrine
execute if items entity @s weapon.mainhand {BAR('objet')} run return 0
execute if items entity @s weapon.mainhand {BAR('armure')} run return 0
execute if items entity @s weapon.mainhand minecraft:name_tag[minecraft:custom_name] run return run function {N}:cartel_ecrire
execute if entity {LA('interaction', 'wz_vt_objet')} run return run function {N}:agir_objet
execute if entity {LA('interaction', 'wz_vt_armure')} run function {N}:agir_armure"""
F["agir_gauche"] = f"""execute unless predicate {N}:accroupi run return run {DIRE('@s', 'Accroupi + clic gauche : démonter la vitrine')}
execute at {LA('interaction')} run function {N}:demonter"""
F["cartel_ecrire"] = f"""data modify entity {CARTEL} text set from entity @s SelectedItem.components.{NOMC}
tag {CARTEL} add wz_vt_fixe
{DIRE('@s', 'Cartel mis à jour', 'gold')}"""
F["cartel_vider"] = f"""execute as @e[type=text_display,tag=wz_vt_la,tag=!wz_vt_fixe] run data modify entity @s text set value \"\""""

UN = '{"function":"minecraft:set_count","count":1}'
MOINS = '{"function":"minecraft:set_count","count":-1,"add":true}'
F["agir_objet"] = f"""execute if items entity @s weapon.mainhand * run return run function {N}:objet_poser
execute if predicate {N}:accroupi run return run function {N}:objet_retirer
execute as {CONTENU} at @s run rotate @s ~45 ~"""
F["objet_poser"] = f"""function {N}:objet_retirer
item replace entity {CONTENU} container.0 from entity @s weapon.mainhand
item modify entity {CONTENU} container.0 {UN}
execute if entity @s[gamemode=!creative] run item modify entity @s weapon.mainhand {MOINS}
data merge entity {CONTENU} {{transformation:{{translation:[0f,0f,0f],scale:[0.75f,0.75f,0.75f]}}}}
# les têtes sont petites et basses : agrandies et posées sur le velours
execute if items entity {CONTENU} container.0 #minecraft:skulls run data merge entity {CONTENU} {{transformation:{{translation:[0f,-0.1f,0f],scale:[1.1f,1.1f,1.1f]}}}}
data modify entity @e[type=text_display,tag=wz_vt_la,tag=!wz_vt_fixe,limit=1] text set from entity {CONTENU} item.components."minecraft:item_name"
data modify entity @e[type=text_display,tag=wz_vt_la,tag=!wz_vt_fixe,limit=1] text set from entity {CONTENU} item.components.{NOMC}
execute as @e[type=text_display,tag=wz_vt_la,tag=!wz_vt_fixe] run function {N}:dorer
playsound minecraft:entity.item_frame.add_item block @a[distance=..16] ~ ~ ~ 1 1"""
F["objet_retirer"] = f"""execute unless items entity {CONTENU} container.0 * run return 0
summon item ~ ~0.5 ~ {{Tags:["wz_vt_rendu"],PickupDelay:0s,Item:{{id:"minecraft:stone",count:1}}}}
data modify entity @e[type=item,tag=wz_vt_rendu,limit=1] Item set from entity {CONTENU} item
tag @e[type=item,tag=wz_vt_rendu] remove wz_vt_rendu
item replace entity {CONTENU} container.0 with minecraft:air
function {N}:cartel_vider"""

SL = [("head", "armor.head"), ("chest", "armor.chest"), ("legs", "armor.legs"), ("feet", "armor.feet"),
      ("mainhand", "weapon.mainhand"), ("offhand", "weapon.offhand")]
H = lambda c: f"run return run function {N}:piece_poser " + '{cle:"%s",place:"%s"}' % (c, dict(SL)[c])
det = [f"execute if items entity @s weapon.mainhand * if predicate {N}:accroupi {H('head')}"]
det += [f'execute if data entity @s SelectedItem.components."minecraft:equippable"{{slot:"{c}"}} {H(c)}' for c, _ in SL[:4]]
det += [f"execute if items entity @s weapon.mainhand #{N}:{t} {H(c)}" for t, c in
        (("tete", "head"), ("torse", "chest"), ("jambes", "legs"), ("pieds", "feet"))]
DEV = f"data modify entity {MANNEQUIN} DisabledSlots set value 4144896"  # bits 0-5 libres : sinon /item échoue (MC-279908)
F["agir_armure"] = "\n".join([DEV] + det + [
    f"execute if items entity @s weapon.mainhand * run return run {DIRE('@s', 'Les armes et objets vont dans un présentoir à objet', 'red')}",
    f"execute if predicate {N}:accroupi run return run function {N}:armure_retirer",
    f"execute if items entity {MANNEQUIN} weapon.* * run return run function {N}:rendre_arme",
    f"execute as {MANNEQUIN} at @s run function {N}:tourne_mannequin"])
F["piece_poser"] = f"""$function {N}:piece_retirer {{cle:"$(cle)",place:"$(place)"}}
$item replace entity {MANNEQUIN} $(place) from entity @s weapon.mainhand
$execute unless items entity {MANNEQUIN} $(place) * run return run {DIRE('@s', 'Cette pièce ne se pose pas ici', 'red')}
$item modify entity {MANNEQUIN} $(place) {UN}
execute if entity @s[gamemode=!creative] run item modify entity @s weapon.mainhand {MOINS}
# le cartel prend le nom du plastron, ou à défaut celui de la première pièce posée
scoreboard players set #nom wz_vt 0
$execute if items entity {MANNEQUIN} armor.chest * store success score #nom wz_vt if data storage {N}:t {{$(cle):1b}}
execute if data entity {CARTEL} {{text:""}} run scoreboard players set #nom wz_vt 1
$execute if score #nom wz_vt matches 1 run data modify entity @e[type=text_display,tag=wz_vt_la,tag=!wz_vt_fixe,limit=1] text set from entity {MANNEQUIN} equipment.$(cle).components.{NOMC}
execute if score #nom wz_vt matches 1 as @e[type=text_display,tag=wz_vt_la,tag=!wz_vt_fixe] run function {N}:dorer
function {N}:tenue
playsound minecraft:item.armor.equip_leather block @a[distance=..16] ~ ~ ~ 1 1"""
# simplification : pas de stockage, le plastron se reconnaît à sa clé
F["piece_poser"] = F["piece_poser"].replace(
    f"$execute as {MANNEQUIN} if items", f"execute as {MANNEQUIN} if items").replace(
    f"$execute if items entity {MANNEQUIN} armor.chest * store success score #nom wz_vt if data storage {N}:t {{$(cle):1b}}",
    f"data modify storage {N}:t cle set value \"\"\n$data modify storage {N}:t cle set value \"$(cle)\"\nexecute if data storage {N}:t {{cle:\"chest\"}} run scoreboard players set #nom wz_vt 1")
F["piece_retirer"] = f"""$execute unless items entity {MANNEQUIN} $(place) * run return 0
summon item ~ ~0.5 ~ {{Tags:["wz_vt_rendu"],PickupDelay:0s,Item:{{id:"minecraft:stone",count:1}}}}
$data modify entity @e[type=item,tag=wz_vt_rendu,limit=1] Item set from entity {MANNEQUIN} equipment.$(cle)
tag @e[type=item,tag=wz_vt_rendu] remove wz_vt_rendu
$item replace entity {MANNEQUIN} $(place) with minecraft:air"""
F["armure_retirer"] = "\n".join([DEV] + [f'function {N}:piece_retirer {{cle:"{c}",place:"{p}"}}' for c, p in SL] +
                                [f"data modify entity {MANNEQUIN} ShowArms set value 0b", f"execute as {MANNEQUIN} at @s run function {N}:bras", f"function {N}:cartel_vider"])
# les armes se présentent à part : replier le bras décroche l'épaulière, le laisser fait sortir la lame du verre
F["bras"] = """data modify entity @s ShowArms set value 0b
data modify entity @s Pose.RightArm set value [-15f,0f,10f]"""
F["rendre_arme"] = f"""function {N}:piece_retirer {{cle:"mainhand",place:"weapon.mainhand"}}
function {N}:piece_retirer {{cle:"offhand",place:"weapon.offhand"}}
execute as {MANNEQUIN} run function {N}:bras
data modify entity {LIBRE} text set from entity {MANNEQUIN} equipment.chest.components.{NOMC}
execute as {LIBRE} run function {N}:dorer
function {N}:tenue
{DIRE('@s', "L'arme t'est rendue : elle se présente dans un présentoir à objet", 'gold')}"""
F["tourne_mannequin"] = """# de face, trois quarts gauche, trois quarts droite : au-delà les épaules sortiraient du verre
scoreboard players add @s wz_vt 1
execute if score @s wz_vt matches 1 run return run rotate @s ~-25 ~
execute if score @s wz_vt matches 2 run return run rotate @s ~50 ~
scoreboard players set @s wz_vt 0
rotate @s ~-25 ~"""

F["demonter"] = f"""# à la position de la vitrine, par le joueur
execute if entity {LA('interaction', 'wz_vt_objet')} at @s run function {N}:objet_retirer
execute if entity {LA('interaction', 'wz_vt_armure')} at @s run function {N}:armure_retirer
execute if entity {LA('interaction', 'wz_vt_objet')} run give @s {BAR('objet')[:-1]},minecraft:item_name={{text:"{ID['objet']}",color:"gold"}}] 1
execute if entity {LA('interaction', 'wz_vt_armure')} run give @s {BAR('armure')[:-1]},minecraft:item_name={{text:"{ID['armure']}",color:"gold"}}] 1
execute if entity {LA('interaction', 'wz_vt_tapis')} positioned ~ ~0.9375 ~ run function {N}:vider_blocs
execute unless entity {LA('interaction', 'wz_vt_tapis')} run function {N}:vider_blocs
playsound minecraft:block.glass.break block @a[distance=..16] ~ ~ ~ 0.6 1.2
kill @e[tag=wz_vt_la]"""
F["vider_blocs"] = f"""execute if block ~ ~ ~ minecraft:barrier run setblock ~ ~ ~ minecraft:air
execute if entity {LA('interaction', 'wz_vt_objet')} if block ~ ~1 ~ minecraft:barrier run setblock ~ ~1 ~ minecraft:air
execute if entity {LA('interaction', 'wz_vt_armure')} if block ~ ~1 ~ minecraft:light run setblock ~ ~1 ~ minecraft:air
execute if entity {LA('interaction', 'wz_vt_armure')} if block ~ ~2 ~ minecraft:barrier run setblock ~ ~2 ~ minecraft:air"""

# --- réglages : vitrine la plus proche
# vitrine collée par WorldEdit : elle arrive sans numéro, on lui en donne un avec ses pièces (même colonne)
F["adopter"] = f"""scoreboard players add #suivant wz_vt_id 1
scoreboard players operation @s wz_vt_id = #suivant wz_vt_id
execute positioned ~-0.5 ~-0.5 ~-0.5 as @e[tag=wz_vt,type=!interaction,dx=0,dy=3,dz=0] unless score @s wz_vt_id matches 1.. run scoreboard players operation @s wz_vt_id = #suivant wz_vt_id"""
F["viser"] = f"""execute as @e[type=interaction,tag=wz_vt_zone,distance=..6] unless score @s wz_vt_id matches 1.. at @s run function {N}:adopter
tag @e[tag=wz_vt_la] remove wz_vt_la
scoreboard players set #vise wz_vt_id 0
scoreboard players operation #vise wz_vt_id = @e[type=interaction,tag=wz_vt_zone,distance=..6,sort=nearest,limit=1] wz_vt_id
execute if score #vise wz_vt_id matches 0 run return run {DIRE('@s', 'Aucune vitrine à moins de 6 blocs', 'red')}
execute as @e[tag=wz_vt,distance=..12] if score @s wz_vt_id = #vise wz_vt_id run tag @s add wz_vt_la"""
for nom, d in (("agrandir", 10), ("reduire", -10)):
    F[nom] = f"""function {N}:viser
execute as {CONTENU} run function {N}:_taille {{pas:{d}}}
tag @e[tag=wz_vt_la] remove wz_vt_la"""
F["_taille"] = """execute store result score #taille wz_vt run data get entity @s transformation.scale[0] 100
$scoreboard players add #taille wz_vt $(pas)
execute if score #taille wz_vt matches ..14 run scoreboard players set #taille wz_vt 15
execute if score #taille wz_vt matches 251.. run scoreboard players set #taille wz_vt 250
execute store result entity @s transformation.scale[0] float 0.01 run scoreboard players get #taille wz_vt
execute store result entity @s transformation.scale[1] float 0.01 run scoreboard players get #taille wz_vt
execute store result entity @s transformation.scale[2] float 0.01 run scoreboard players get #taille wz_vt""".replace("$scoreboard players add #taille wz_vt $(pas)", "$scoreboard players set #pas wz_vt $(pas)\nscoreboard players operation #taille wz_vt += #pas wz_vt")
for nom, d in (("monter", "0.05"), ("descendre", "-0.05")):
    F[nom] = f"""function {N}:viser
execute as {CONTENU} at @s run tp @s ~ ~{d} ~
tag @e[tag=wz_vt_la] remove wz_vt_la"""
F["cartel_auto"] = f"""function {N}:viser
tag {CARTEL} remove wz_vt_fixe
data modify entity {CARTEL} text set value \"\"
data modify entity {CARTEL} text set from entity {CONTENU} item.components.{NOMC}
data modify entity {CARTEL} text set from entity {MANNEQUIN} equipment.chest.components.{NOMC}
execute as {CARTEL} run function {N}:dorer
tag @e[tag=wz_vt_la] remove wz_vt_la"""
F["retirer"] = f"""function {N}:viser
execute at {LA('interaction')} run function {N}:demonter
tag @e[tag=wz_vt_la] remove wz_vt_la"""
OR = '"#F4D98B"'
F["dorer"] = f"""# nom brut de l'objet, une seule couleur claire : lisible sur la plaque noire
execute if data entity @s {{text:""}} run return 0
data modify storage {N}:t nom set value {{text:"",color:{OR},extra:[]}}
data modify storage {N}:t nom.extra append from entity @s text
data modify storage {N}:t nom.extra[0].color set value {OR}
data modify storage {N}:t nom.extra[0].extra[].color set value {OR}
data modify storage {N}:t nom.extra[0].extra[].extra[].color set value {OR}
data modify entity @s text set from storage {N}:t nom
data modify entity @s transformation.translation[1] set value 0.04f
tag @s add wz_vt_dore"""
# deux pièces d'un même ensemble : le cartel prend le nom de l'ensemble (identifiants MMOItems d'Imperia)
TENUES = {"Tenue des Glaces": "CASQUE_GLACE PLASTRON_GLACE JAMBIERE_GLACE BOTTES_GLACE",
          "Tenue du Kraken": "JAMBIERE_KRAKEN BOTTES_KRAKEN",
          "Tenue de Noël": "TENUE_NOEL_CASQUE TENUE_NOEL_PLASTRON TENUE_NOEL_PANTALON TENUE_NOEL_BOTTES",
          "Tenue du Père Fouettard": "TENUE_PEREF_CASQUE TENUE_PEREF_PLASTRON TENUE_PEREF_PANTALON TENUE_PEREF_BOTTES",
          "Tenue de Jack Frost": "TUNIQUE_JACKFROST_PLASTRON TUNIQUE_JACKFROST_JAMBIERE TUNIQUE_JACKFROST_BOTTE"}
L = []
for nom, ids in TENUES.items():
    test = "*[" + "|".join('minecraft:custom_data~{MMOITEMS_ITEM_ID:"%s"}' % i for i in ids.split()) + "]"
    L += [f"execute store result score #a wz_vt if items entity {MANNEQUIN} armor.* {test}",
          f"execute store result score #b wz_vt if items entity {MANNEQUIN} weapon.* {test}",
          "scoreboard players operation #a wz_vt += #b wz_vt",
          f'execute if score #a wz_vt matches 2.. run data modify entity {LIBRE} text set value {{text:"{nom}",color:{OR}}}',
          f"execute if score #a wz_vt matches 2.. run data modify entity {LIBRE} transformation.translation[1] set value 0.04f",
          f"execute if score #a wz_vt matches 2.. run tag {LIBRE} add wz_vt_dore"]
F["tenue"] = "\n".join(L)
F["_nommer"] = f"""tag @e[tag=wz_vt_la] remove wz_vt_la
scoreboard players operation #vise wz_vt_id = @s wz_vt_id
execute as @e[tag=wz_vt,distance=..6] if score @s wz_vt_id = #vise wz_vt_id run tag @s add wz_vt_la
execute unless items entity @s weapon.* * run function {N}:bras
function {N}:tenue
tag @e[tag=wz_vt_la] remove wz_vt_la"""
F["nommer_tenues"] = f"""# présentoirs déjà habillés, partout où le terrain est chargé
execute as @e[type=interaction,tag=wz_vt_zone] unless score @s wz_vt_id matches 1.. at @s run function {N}:adopter
execute as @e[type=armor_stand,tag=wz_vt_mannequin] at @s run function {N}:_nommer"""
F["dorer_tout"] = f"execute as @e[type=text_display,tag=wz_vt_cartel,tag=!wz_vt_dore,tag=!wz_vt_fixe] run function {N}:dorer\nexecute as @e[type=text_display,tag=wz_vt_cartel] run data modify entity @s transformation.translation[1] set value 0.04f"
F["retirer_tout"] = f"""# 15 blocs autour ; les objets exposés tombent sur place
execute as @e[type=interaction,tag=wz_vt_zone,distance=..15] at @s run function {N}:retirer"""
F["boite"] = f"""give @s minecraft:brown_shulker_box[minecraft:item_name={{text:"Vitrines du musée",color:"gold"}},minecraft:container=[{{slot:0,item:{OBJET('objet', 64)}}},{{slot:1,item:{OBJET('armure', 64)}}}]] 1
function {N}:aide"""
AIDE = ["Vitrines du musée", "Poser : face à toi, sur sol ou tapis.", "Clic droit avec un objet : l'exposer. Main vide : le tourner.",
        "Accroupi, main vide, clic droit : le reprendre.", "Armure : clic droit avec chaque pièce ; accroupi, l'objet va sur la tête.",
        "Étiquette renommée + clic droit : écrire le cartel (cartel_auto pour revenir au nom de l'objet).",
        "Accroupi + clic gauche : démonter. Tout enlever à 15 blocs : /function wz_vitrine:retirer_tout (les objets tombent au sol).",
        "Cartels déjà posés : /function wz_vitrine:dorer_tout (en doré), puis nommer_tenues (nom de l'ensemble).", "Réglages : /function wz_vitrine:agrandir, reduire, monter, descendre.",
        "Hors créatif, seuls les joueurs avec /tag <joueur> add wz_conservateur peuvent y toucher."]
F["aide"] = "\n".join("tellraw @s " + json.dumps({"text": t, "color": "gray" if i else "gold"}, ensure_ascii=False) for i, t in enumerate(AIDE))

J = {"data/minecraft/tags/function/load.json": {"values": [f"{N}:load"]},
     f"data/{N}/predicate/accroupi.json": {"condition": "minecraft:entity_properties", "entity": "this", "predicate": {"flags": {"is_sneaking": True}}},
     f"data/{N}/tags/item/tete.json": {"values": ["#minecraft:head_armor", "#minecraft:skulls", "minecraft:carved_pumpkin", "minecraft:jack_o_lantern"]},
     f"data/{N}/tags/item/torse.json": {"values": ["#minecraft:chest_armor", "minecraft:elytra"]},
     f"data/{N}/tags/item/jambes.json": {"values": ["#minecraft:leg_armor"]},
     f"data/{N}/tags/item/pieds.json": {"values": ["#minecraft:foot_armor"]}}
for k in ID:
    for pre, trig in (("pose", "placed_block"), ("utilise", "item_used_on_block")):
        J[f"data/{N}/advancement/{pre}_{k}.json"] = {"criteria": {"pose": {"trigger": "minecraft:" + trig, "conditions": {"location": [
            {"condition": "minecraft:match_tool", "predicate": {"items": "minecraft:barrier", "components": {"minecraft:item_model": f"wozorfoz:vitrine_{k}"}}}]}}},
            "rewards": {"function": f"{N}:main_{k}"}}
for sens, trig in (("droit", "player_interacted_with_entity"), ("gauche", "player_hurt_entity")):
    J[f"data/{N}/advancement/clic_{sens}.json"] = {"criteria": {"clic": {"trigger": "minecraft:" + trig, "conditions": {"entity": [
        {"condition": "minecraft:entity_properties", "entity": "this", "predicate": {"type": "minecraft:interaction", "nbt": '{Tags:["wz_vt_zone"]}'}}]}}},
        "rewards": {"function": f"{N}:clic_{sens}"}}
for c, t in F.items():
    for l in t.split("\n"):
        assert l.startswith("$") == ("$(" in l), (c, l)
meta = {"pack": {"description": "Vitrines du musée de l'Empire", "pack_format": 88, "min_format": 88, "max_format": 88}}
with zipfile.ZipFile(f"{RACINE}/datapacks/{N}.zip", "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("pack.mcmeta", json.dumps(meta, ensure_ascii=False, indent=1))
    for c, o in J.items():
        z.writestr(c, json.dumps(o, ensure_ascii=False, indent=1))
    for c, t in F.items():
        z.writestr(f"data/{N}/function/{c}.mcfunction", t.strip() + "\n")
print(len(F), "fonctions,", len(J), "fichiers JSON ;", len(OBJ), "et", len(ARM), "éléments")
