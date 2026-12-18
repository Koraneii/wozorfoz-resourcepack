"""Antre du wendigo (wz_nature) : enlèvement, réveil dans la grotte, fuite silencieuse, repas.
Écrit les fonctions dans le datapack décompressé passé en argument."""
import sys

D = sys.argv[1] + "/data/wz_nature/function/"
F = {}

# quaternions : penché sur la carcasse (26° / 34°), debout
PENCHE_A = "[0f,0f,0.2250f,0.9744f]"
PENCHE_B = "[0f,0f,0.2924f,0.9563f]"
DEBOUT = "[0f,0f,0f,1f]"


def tr(rot, ty="-0.35f"):
    return ("{left_rotation:" + rot + ",right_rotation:[0f,0f,0f,1f],translation:[0f," + ty +
            ",0f],scale:[1f,1f,1f]}")


# ------------------------------------------------------------------ pose des repères
F["antre_reveil_poser"] = """# Point où le prisonnier se réveille (on peut en poser plusieurs : tirage au hasard)
summon marker ~ ~ ~ {Tags:["wz_nat_antre","wz_nat_antre_reveil"]}
particle minecraft:happy_villager ~ ~0.5 ~ 0.3 0.3 0.3 0 15
tellraw @s {"text":"Antre : point de réveil posé.","color":"dark_red"}
"""
F["antre_repas_poser"] = """# Là où le wendigo mange : tiens-toi à sa place, en regardant la carcasse (il tournera le dos à la grotte)
kill @e[type=marker,tag=wz_nat_antre_repas]
kill @e[type=item_display,tag=wz_nat_antre_w]
summon marker ~ ~ ~ {Tags:["wz_nat_antre","wz_nat_antre_repas","wz_nat_antre_neuf"]}
execute as @e[type=marker,tag=wz_nat_antre_neuf] run tp @s ~ ~ ~ ~ 0
tag @e[type=marker,tag=wz_nat_antre_neuf] remove wz_nat_antre_neuf
function wz_nature:antre_wendigo_repas
tellraw @s {"text":"Antre : le wendigo mange ici, dos à la grotte.","color":"dark_red"}
"""
F["antre_sortie_poser"] = """# Sortie : un joueur qui passe à moins de 2,5 blocs s'échappe (pose-en plusieurs pour une sortie large)
summon marker ~ ~ ~ {Tags:["wz_nat_antre","wz_nat_antre_sortie"]}
particle minecraft:happy_villager ~ ~0.5 ~ 1 0.5 1 0 25
tellraw @s {"text":"Antre : sortie posée (rayon 2,5 blocs).","color":"dark_red"}
"""
F["antre_liberte_poser"] = """# Facultatif : là où réapparaît celui qui s'échappe (sinon il reste à la sortie)
kill @e[type=marker,tag=wz_nat_antre_liberte]
summon marker ~ ~ ~ {Tags:["wz_nat_antre","wz_nat_antre_liberte"]}
tellraw @s {"text":"Antre : point de liberté posé.","color":"dark_red"}
"""
F["antre_montrer"] = """execute as @e[type=marker,tag=wz_nat_antre_reveil] at @s run particle minecraft:dust{color:[0.2,1.0,0.2],scale:2} ~ ~0.5 ~ 0.2 0.4 0.2 0 20 force @a
execute as @e[type=marker,tag=wz_nat_antre_repas] at @s run particle minecraft:dust{color:[1.0,0.1,0.1],scale:2} ~ ~0.5 ~ 0.2 0.4 0.2 0 20 force @a
execute as @e[type=marker,tag=wz_nat_antre_sortie] at @s run particle minecraft:dust{color:[1.0,1.0,0.2],scale:2} ~ ~0.5 ~ 1.2 0.4 1.2 0 60 force @a
execute as @e[type=marker,tag=wz_nat_antre_liberte] at @s run particle minecraft:dust{color:[0.3,0.6,1.0],scale:2} ~ ~0.5 ~ 0.2 0.4 0.2 0 20 force @a
tellraw @s {"text":"Antre : vert = réveil, rouge = repas, jaune = sortie, bleu = liberté.","color":"dark_red"}
"""
F["antre_retirer"] = """# retire le repère d'antre le plus proche (3 blocs)
execute as @e[type=marker,tag=wz_nat_antre,distance=..3,sort=nearest,limit=1] run tag @s add wz_nat_antre_x
execute if entity @e[type=marker,tag=wz_nat_antre_x,tag=wz_nat_antre_repas] run kill @e[type=item_display,tag=wz_nat_antre_w]
kill @e[type=marker,tag=wz_nat_antre_x]
"""
F["antre_retirer_tout"] = """kill @e[type=marker,tag=wz_nat_antre]
kill @e[type=item_display,tag=wz_nat_antre_w]
tellraw @s {"text":"Antre retirée : le wendigo tue de nouveau sur place.","color":"dark_red"}
"""
F["antre_essai"] = """# se faire enlever soi-même pour tester (en survie de préférence)
execute unless entity @e[type=marker,tag=wz_nat_antre_reveil] run return run tellraw @s {"text":"Pose d'abord un point de réveil (antre_reveil_poser).","color":"red"}
function wz_nature:antre_enlever
"""

# ------------------------------------------------------------------ le wendigo à table
F["antre_wendigo_repas"] = """# (n'importe où) remet le wendigo penché sur sa carcasse, dos à la grotte
execute unless entity @e[type=item_display,tag=wz_nat_antre_w] as @e[type=marker,tag=wz_nat_antre_repas,limit=1] at @s run summon item_display ~ ~0.5 ~ {Tags:["wz_nat_antre_w"],item_display:"fixed",view_range:2f,teleport_duration:6,item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:nature_wendigo"}}}
execute as @e[type=marker,tag=wz_nat_antre_repas,limit=1] at @s rotated as @s rotated ~-90 0 run tp @e[type=item_display,tag=wz_nat_antre_w] ~ ~0.5 ~ ~ 0
execute as @e[type=item_display,tag=wz_nat_antre_w] run data merge entity @s {start_interpolation:0,interpolation_duration:10,transformation:""" + tr(PENCHE_A) + """}
tag @e[type=item_display,tag=wz_nat_antre_w] remove wz_nat_antre_debout
"""
F["antre_mastiquer"] = """# (en tant que wendigo de l'antre) mâchonne, tête qui plonge et remonte, os qui craquent
execute if entity @s[tag=wz_nat_antre_debout] run return 0
scoreboard players add #mast wz_nat 1
execute if score #mast wz_nat matches 2.. run scoreboard players set #mast wz_nat 0
execute if score #mast wz_nat matches 0 run data merge entity @s {start_interpolation:0,interpolation_duration:5,transformation:""" + tr(PENCHE_B) + """}
execute if score #mast wz_nat matches 1 run data merge entity @s {start_interpolation:0,interpolation_duration:5,transformation:""" + tr(PENCHE_A) + """}
execute if predicate {condition:"minecraft:random_chance",chance:0.45} run playsound minecraft:entity.generic.eat hostile @a[distance=..24] ~ ~1.5 ~ 0.9 0.5
execute if predicate {condition:"minecraft:random_chance",chance:0.15} run playsound minecraft:block.bone_block.break hostile @a[distance=..24] ~ ~1.2 ~ 1 0.6
execute if predicate {condition:"minecraft:random_chance",chance:0.08} run playsound minecraft:entity.horse.breathe hostile @a[distance=..20] ~ ~2.5 ~ 0.6 0.45
execute if predicate {condition:"minecraft:random_chance",chance:0.1} run playsound minecraft:block.pointed_dripstone.drip_water ambient @a[distance=..20] ~ ~3 ~ 0.6 0.8
"""

# ------------------------------------------------------------------ enlèvement
F["antre_enlever"] = """# (en tant que joueur attrapé) noir complet, on le traîne, puis il se réveille dans l'antre
tag @s remove wz_nat_proie
tag @s add wz_nat_captif
tag @s remove wz_nat_alerte
scoreboard players set @s wz_nat_ae 0
scoreboard players set @s wz_nat_at 0
scoreboard players set @s wz_nat_bruit 0
execute store result score @s wz_nat_atl run random value 120..180
execute if entity @s[gamemode=survival] run tag @s add wz_nat_survie
execute if entity @s[gamemode=survival] run gamemode adventure @s
effect give @s minecraft:blindness 6 0 true
effect give @s minecraft:darkness 8 0 true
effect give @s minecraft:slowness 6 255 true
title @s clear
schedule function wz_nature:antre_boucle 5t replace
"""
F["antre_transport"] = """# (en tant que prisonnier, état 0) pas lourds, souffle, on est traîné… puis réveil dans l'antre
scoreboard players add @s wz_nat_at 1
execute if score @s wz_nat_at matches 1 at @s run playsound minecraft:entity.ravager.step hostile @s ~ ~ ~ 0.9 0.5
execute if score @s wz_nat_at matches 2 at @s run playsound minecraft:block.gravel.step hostile @s ~ ~ ~ 1 0.6
execute if score @s wz_nat_at matches 3 at @s run playsound minecraft:entity.horse.breathe hostile @s ~ ~ ~ 1 0.45
execute if score @s wz_nat_at matches 4 at @s run playsound minecraft:block.grass.break hostile @s ~ ~ ~ 1 0.6
execute if score @s wz_nat_at matches 5 at @s run playsound minecraft:entity.ravager.step hostile @s ~ ~ ~ 0.9 0.45
execute if score @s wz_nat_at matches 6 run tp @s @e[type=marker,tag=wz_nat_antre_reveil,sort=random,limit=1]
execute if score @s wz_nat_at matches 7 at @s run playsound minecraft:block.gravel.step hostile @s ~ ~ ~ 1 0.5
execute if score @s wz_nat_at matches 9 at @s run playsound minecraft:entity.horse.breathe hostile @s ~ ~ ~ 0.8 0.4
execute if score @s wz_nat_at matches 12 at @s run playsound minecraft:entity.warden.heartbeat master @s ~ ~ ~ 1 0.8
execute if score @s wz_nat_at matches 14.. run function wz_nature:antre_reveil
"""
F["antre_reveil"] = """# (en tant que prisonnier) il reprend conscience, encore engourdi quelques secondes
scoreboard players set @s wz_nat_ae 1
scoreboard players set @s wz_nat_at 0
scoreboard players set @s wz_nat_bruit 0
scoreboard players set @s wz_nat_marche 0
scoreboard players set @s wz_nat_course 0
scoreboard players set @s wz_nat_saut 0
effect give @s minecraft:slowness 3 255 true
effect give @s minecraft:nausea 4 0 true
function wz_nature:antre_wendigo_repas
"""

# ------------------------------------------------------------------ boucle
F["antre_boucle"] = """# toutes les 5 ticks tant qu'il y a des prisonniers
execute unless entity @a[tag=wz_nat_captif] run return run function wz_nature:antre_wendigo_repas
schedule function wz_nature:antre_boucle 5t replace
execute as @a[tag=wz_nat_captif,scores={wz_nat_ae=0}] run function wz_nature:antre_transport
execute as @a[tag=wz_nat_captif,scores={wz_nat_ae=1}] at @s run function wz_nature:antre_tenir
execute as @a[tag=wz_nat_captif,scores={wz_nat_ae=2}] at @s run function wz_nature:antre_condamne
execute if entity @a[tag=wz_nat_captif,scores={wz_nat_ae=1},tag=!wz_nat_alerte] as @e[type=item_display,tag=wz_nat_antre_w] at @s run function wz_nature:antre_mastiquer
"""
F["antre_tenir"] = """# (en tant que prisonnier éveillé) le bruit s'accumule ; trop de bruit ou trop de temps : il se retourne
# perdu ailleurs (mort, téléporté) : on le libère sans bruit
execute unless entity @e[type=marker,tag=wz_nat_antre_reveil,distance=..96] run return run function wz_nature:antre_liberer
execute if entity @e[type=marker,tag=wz_nat_antre_sortie,distance=..2.5] run return run function wz_nature:antre_evasion
scoreboard players add @s wz_nat_at 1
# bruit : marcher (cm / 8), courir (cm / 2), sauter (+25) ; accroupi = silence ; retombe doucement
scoreboard players operation @s wz_nat_marche /= #8 wz_nat
scoreboard players operation @s wz_nat_course /= #2 wz_nat
scoreboard players operation @s wz_nat_bruit += @s wz_nat_marche
scoreboard players operation @s wz_nat_bruit += @s wz_nat_course
scoreboard players operation @s wz_nat_saut *= #25 wz_nat
scoreboard players operation @s wz_nat_bruit += @s wz_nat_saut
scoreboard players set @s wz_nat_marche 0
scoreboard players set @s wz_nat_course 0
scoreboard players set @s wz_nat_saut 0
scoreboard players remove @s wz_nat_bruit 3
execute if score @s wz_nat_bruit matches ..-1 run scoreboard players set @s wz_nat_bruit 0
# il cesse de mâcher et dresse l'oreille…
execute if score @s wz_nat_bruit matches 50.. if entity @s[tag=!wz_nat_alerte] run function wz_nature:antre_oreille
execute if score @s wz_nat_bruit matches ..29 if entity @s[tag=wz_nat_alerte] run tag @s remove wz_nat_alerte
# … puis se retourne
execute if score @s wz_nat_bruit matches 100.. run return run function wz_nature:antre_reveiller
execute if score @s wz_nat_at >= @s wz_nat_atl run function wz_nature:antre_reveiller
"""
F["antre_oreille"] = """tag @s add wz_nat_alerte
execute as @e[type=item_display,tag=wz_nat_antre_w] at @s run playsound minecraft:entity.warden.sniff hostile @a[distance=..24] ~ ~2.5 ~ 1 0.6
execute as @e[type=item_display,tag=wz_nat_antre_w] at @s run playsound minecraft:entity.wolf.growl hostile @a[distance=..24] ~ ~2.5 ~ 0.7 0.4
"""
F["antre_reveiller"] = """# (en tant que prisonnier) le wendigo se fige, se redresse et se tourne vers lui
scoreboard players set @s wz_nat_ae 2
scoreboard players set @s wz_nat_at 0
tag @e[type=item_display,tag=wz_nat_antre_w] add wz_nat_antre_debout
execute as @e[type=item_display,tag=wz_nat_antre_w] at @s run data merge entity @s {start_interpolation:0,interpolation_duration:8,transformation:""" + tr(DEBOUT, "0f") + """}
execute as @e[type=item_display,tag=wz_nat_antre_w] at @s facing entity @p[tag=wz_nat_captif,scores={wz_nat_ae=2}] feet rotated ~-90 0 run tp @s ~ ~ ~ ~ 0
execute as @e[type=item_display,tag=wz_nat_antre_w] at @s run playsound minecraft:entity.warden.roar hostile @a[distance=..32] ~ ~2.5 ~ 1.2 0.6
"""
F["antre_condamne"] = """# (en tant que prisonnier repéré) il fond sur lui, cri, puis le repas
scoreboard players add @s wz_nat_at 1
execute if score @s wz_nat_at matches 5 at @s rotated ~ 0 positioned ^ ^ ^1.4 facing entity @s feet rotated ~-90 0 run tp @e[type=item_display,tag=wz_nat_antre_w] ~ ~0.3 ~ ~ 0
execute if score @s wz_nat_at matches 5 at @s run playsound minecraft:entity.ravager.roar hostile @a[distance=..30] ~ ~2 ~ 1.4 0.6
execute if score @s wz_nat_at matches 6 at @s run function wz_nature:wendigo_cri
execute if score @s wz_nat_at matches 9.. run function wz_nature:antre_devore
"""
F["antre_devore"] = """# (en tant que prisonnier) fin du repas
execute if entity @s[tag=wz_nat_survie] run gamemode survival @s
tag @s remove wz_nat_survie
tag @s remove wz_nat_captif
tag @s remove wz_nat_alerte
gamerule showDeathMessages false
tellraw @a [{selector:"@s",color:"gray"},{text:" a été dévoré par le wendigo",color:"dark_red"}]
kill @s
gamerule showDeathMessages true
schedule function wz_nature:antre_wendigo_repas 40t replace
"""
F["antre_evasion"] = """# (en tant que prisonnier) il a trouvé la sortie
execute if entity @s[tag=wz_nat_survie] run gamemode survival @s
tag @s remove wz_nat_survie
tag @s remove wz_nat_captif
tag @s remove wz_nat_alerte
effect clear @s minecraft:slowness
effect clear @s minecraft:darkness
execute if entity @e[type=marker,tag=wz_nat_antre_liberte] run tp @s @e[type=marker,tag=wz_nat_antre_liberte,sort=random,limit=1]
title @s times 10 60 20
title @s title ""
title @s subtitle {text:"Tu as échappé au wendigo… cette fois.",color:"dark_red",italic:true}
execute at @s run playsound minecraft:entity.warden.roar hostile @s ~ ~ ~ 0.35 0.5
"""
F["antre_liberer"] = """execute if entity @s[tag=wz_nat_survie] run gamemode survival @s
tag @s remove wz_nat_survie
tag @s remove wz_nat_captif
tag @s remove wz_nat_alerte
"""

for k, v in F.items():
    open(D + k + ".mcfunction", "w", encoding="utf-8").write(v)
print(len(F), "fonctions")
