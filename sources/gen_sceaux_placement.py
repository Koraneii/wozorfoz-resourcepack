"""Placement précis des sceaux : collé à la face visée (murs, sol, plafond), orienté selon cette face."""
import sys
F = sys.argv[1] + "/data/wz_nature/function/"
fn = {}
fn["sceau_rayon"] = """execute unless block ~ ~ ~ #wz_nature:traverse run return run function wz_nature:sceau_touche
scoreboard players add #ray wz_nat 1
execute if score #ray wz_nat matches ..120 positioned ^ ^ ^0.05 run function wz_nature:sceau_rayon
execute if score #ray wz_nat matches 121.. run tellraw @a[tag=wz_nat_traceur] {"text":"Regarde un bloc à moins de 6 blocs.","color":"red"}
"""
fn["sceau_touche"] = """# point d'impact : bloc touché et case d'air juste avant (pour savoir quelle face est visée)
execute align xyz run summon marker ~ ~ ~ {Tags:["wz_nat_sh"]}
execute positioned ^ ^ ^-0.05 align xyz run summon marker ~ ~ ~ {Tags:["wz_nat_sp"]}
scoreboard players set #recul wz_nat 0
function wz_nature:sceau_reculer
"""
fn["sceau_reculer"] = """# recule par pas de 5 mm jusqu'à sortir du bloc : le sceau sera collé à la surface
execute if block ~ ~ ~ #wz_nature:traverse positioned ^ ^ ^-0.005 run return run function wz_nature:sceau_poser_ici
scoreboard players add #recul wz_nat 1
execute if score #recul wz_nat matches ..20 positioned ^ ^ ^-0.005 run function wz_nature:sceau_reculer
"""
fn["sceau_poser_ici"] = """summon item_display ~ ~ ~ {Tags:["wz_nat_sceau","wz_nat_sceau_neuf"],item_display:"fixed",view_range:1.5f,item:{id:"minecraft:paper",count:1}}
# face visée = case d'air - bloc touché
execute store result score #hx wz_nat run data get entity @e[type=marker,tag=wz_nat_sh,limit=1] Pos[0]
execute store result score #hy wz_nat run data get entity @e[type=marker,tag=wz_nat_sh,limit=1] Pos[1]
execute store result score #hz wz_nat run data get entity @e[type=marker,tag=wz_nat_sh,limit=1] Pos[2]
execute store result score #px wz_nat run data get entity @e[type=marker,tag=wz_nat_sp,limit=1] Pos[0]
execute store result score #py wz_nat run data get entity @e[type=marker,tag=wz_nat_sp,limit=1] Pos[1]
execute store result score #pz wz_nat run data get entity @e[type=marker,tag=wz_nat_sp,limit=1] Pos[2]
scoreboard players operation #px wz_nat -= #hx wz_nat
scoreboard players operation #py wz_nat -= #hy wz_nat
scoreboard players operation #pz wz_nat -= #hz wz_nat
kill @e[type=marker,tag=wz_nat_sh]
kill @e[type=marker,tag=wz_nat_sp]
# orientation selon la face : murs (4), sol, plafond ; à défaut, face tournée vers le joueur
scoreboard players set #fait wz_nat 0
execute if score #pz wz_nat matches ..-1 run data merge entity @e[type=item_display,tag=wz_nat_sceau_neuf,limit=1] {Rotation:[180f,0f]}
execute if score #pz wz_nat matches 1.. run data merge entity @e[type=item_display,tag=wz_nat_sceau_neuf,limit=1] {Rotation:[0f,0f]}
execute if score #px wz_nat matches ..-1 run data merge entity @e[type=item_display,tag=wz_nat_sceau_neuf,limit=1] {Rotation:[90f,0f]}
execute if score #px wz_nat matches 1.. run data merge entity @e[type=item_display,tag=wz_nat_sceau_neuf,limit=1] {Rotation:[-90f,0f]}
execute if score #py wz_nat matches 1.. as @e[type=item_display,tag=wz_nat_sceau_neuf,limit=1] rotated as @p[tag=wz_nat_traceur] run tp @s ~ ~ ~ ~ -90
execute if score #py wz_nat matches ..-1 as @e[type=item_display,tag=wz_nat_sceau_neuf,limit=1] rotated as @p[tag=wz_nat_traceur] run tp @s ~ ~ ~ ~ 90
execute store result score #v wz_nat run random value 1..3
execute as @e[type=item_display,tag=wz_nat_sceau_neuf] run function wz_nature:sceau_habiller
tag @e[type=item_display,tag=wz_nat_sceau_neuf] remove wz_nat_sceau_neuf
playsound minecraft:block.honey_block.place block @a[distance=..8] ~ ~ ~ 0.6 0.6
"""
for k, v in fn.items():
    open(F + k + ".mcfunction", "w", encoding="utf-8").write(v)
print("placement :", len(fn), "fonctions")
