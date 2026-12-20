"""Wendigo articulé, étape 2 : chaque wendigo (forêt, antre) devient un « pilote » invisible,
suivi par un squelette articulé qui prend la pose correspondant à ce qu'il fait.
À lancer après gen_wendigo2.py : python3 gen_wendigo2_pilote.py <datapack wz_nature décompressé>"""
import sys, os, json

DP = sys.argv[1]
F = DP + "/data/wz_nature/function/"
fn = {}

CODES = [("repos", 10), ("repas", 10), ("morsure", 4), ("arrache", 4), ("debout", 10), ("bond", 4),
         ("marche_a", 20), ("marche_b", 20), ("course_a", 2), ("course_b", 2), ("mache", 4)]

fn["w2_tick"] = (
    "# (chaque tick) chaque wendigo est suivi par son squelette articulé ; les os sans wendigo disparaissent\n"
    "tag @e[type=item_display,tag=wz_nat_w2,tag=!wz_nat_w2_libre] add wz_nat_w2_orph\n"
    "execute as @e[type=item_display,tag=wz_nat_wendigo] at @s run function wz_nature:w2_pilote\n"
    "execute as @e[type=item_display,tag=wz_nat_antre_w] at @s run function wz_nature:w2_pilote\n"
    "kill @e[type=item_display,tag=wz_nat_w2_orph]\n")

fn["w2_pilote"] = (
    "# (en tant que wendigo « pilote », invisible) son squelette prend sa place et sa pose\n"
    "execute unless score @s wz_nat_w2id matches 1.. run function wz_nature:w2_naitre\n"
    "scoreboard players operation #w2 wz_nat = @s wz_nat_w2id\n"
    "execute if items entity @s contents * run item replace entity @s contents with air\n"
    "# a-t-il bougé ou tourné depuis le tick précédent ?\n"
    "execute store result score #px wz_nat run data get entity @s Pos[0] 100\n"
    "execute store result score #py wz_nat run data get entity @s Pos[1] 100\n"
    "execute store result score #pz wz_nat run data get entity @s Pos[2] 100\n"
    "execute store result score #pr wz_nat run data get entity @s Rotation[0] 10\n"
    "scoreboard players set #bouge wz_nat 0\n"
    "execute unless score #px wz_nat = @s wz_nat_w2x run scoreboard players set #bouge wz_nat 1\n"
    "execute unless score #py wz_nat = @s wz_nat_w2y run scoreboard players set #bouge wz_nat 1\n"
    "execute unless score #pz wz_nat = @s wz_nat_w2z run scoreboard players set #bouge wz_nat 1\n"
    "execute unless score #pr wz_nat = @s wz_nat_w2r run scoreboard players set #bouge wz_nat 1\n"
    "scoreboard players operation @s wz_nat_w2x = #px wz_nat\n"
    "scoreboard players operation @s wz_nat_w2y = #py wz_nat\n"
    "scoreboard players operation @s wz_nat_w2z = #pz wz_nat\n"
    "scoreboard players operation @s wz_nat_w2r = #pr wz_nat\n"
    "tag @s add wz_nat_w2pil\n"
    "execute as @e[type=item_display,tag=wz_nat_w2] if score @s wz_nat_w2id = #w2 wz_nat run function wz_nature:w2_os_suivre\n"
    "tag @s remove wz_nat_w2pil\n"
    "function wz_nature:w2_etat\n")

fn["w2_os_suivre"] = (
    "tag @s remove wz_nat_w2_orph\n"
    "execute if score #bouge wz_nat matches 0 run return 0\n"
    "data modify entity @s teleport_duration set from entity @e[type=item_display,tag=wz_nat_w2pil,limit=1] teleport_duration\n"
    "tp @s @e[type=item_display,tag=wz_nat_w2pil,limit=1]\n")

fn["w2_naitre"] = (
    "# (en tant que pilote sans squelette) lui en donne un, à sa place et dans son lacet\n"
    "scoreboard players add #w2_suiv wz_nat 1\n"
    "scoreboard players operation @s wz_nat_w2id = #w2_suiv wz_nat\n"
    "scoreboard players set @s wz_nat_w2p 0\n"
    "scoreboard players set @s wz_nat_w2x -999999\n"
    "function wz_nature:w2_creer_id\n")

cr = open(F + "w2_creer.mcfunction").read().replace(',"wz_nat_w2_libre"]', "]")   # relançable sans gen_wendigo2
# le squelette d'essai (w2_essai) n'a pas de pilote : il est « libre » et n'est pas nettoyé
open(F + "w2_creer.mcfunction", "w").write(cr.replace('"wz_nat_w2_neuf"]', '"wz_nat_w2_neuf","wz_nat_w2_libre"]'))
cr = cr.replace("scoreboard players add #w2_suiv wz_nat 1\nscoreboard players operation #w2 wz_nat = #w2_suiv wz_nat\n",
                "scoreboard players operation #w2 wz_nat = @s wz_nat_w2id\n")
cr = cr.replace("function wz_nature:w2_pose_repos_4\n", "")
cr = cr.replace("execute as @e[type=item_display,tag=wz_nat_w2_neuf] run tp @s ~ ~ ~ ~ 0\n",
                "execute rotated as @s as @e[type=item_display,tag=wz_nat_w2_neuf] run tp @s ~ ~ ~ ~ 0\n")
fn["w2_creer_id"] = cr

e = ("# (en tant que pilote) choisit la pose ; ne l'applique que si elle change\n"
     "scoreboard players set #wp wz_nat 1\n"
     "execute if entity @s[tag=wz_nat_antre_w] run function wz_nature:w2_etat_antre\n"
     "execute if entity @s[tag=wz_nat_wendigo] run function wz_nature:w2_etat_foret\n"
     "execute if score #wp wz_nat = @s wz_nat_w2p run return 0\n"
     "scoreboard players operation @s wz_nat_w2p = #wp wz_nat\n")
for i, (n, du) in enumerate(CODES, 1):
    e += f"execute if score #wp wz_nat matches {i} run function wz_nature:w2_pose_{n}_{du}\n"
fn["w2_etat"] = e
fn["w2_etat_antre"] = (
    "scoreboard players set #wp wz_nat 2\n"
    "execute if score #mast wz_nat matches 0 run scoreboard players set #wp wz_nat 3\n"
    "execute if score #mast wz_nat matches 1 run scoreboard players set #wp wz_nat 4\n"
    "execute if entity @s[tag=wz_nat_antre_debout] run scoreboard players set #wp wz_nat 5\n"
    "execute if entity @s[tag=wz_nat_w2bond] run scoreboard players set #wp wz_nat 6\n"
    "# il mâche : pendant le repas, la mâchoire s'ouvre et se referme (cycle de 16 ticks)\n"
    "execute store result score #mch wz_nat run time query gametime\n"
    "scoreboard players set #c16 wz_nat 16\n"
    "scoreboard players operation #mch wz_nat %= #c16 wz_nat\n"
    "execute if score #wp wz_nat matches 2 if score #mch wz_nat matches 8.. run scoreboard players set #wp wz_nat 11\n")
fn["w2_etat_foret"] = (
    "scoreboard players set #wp wz_nat 7\n"
    "execute if entity @s[tag=wz_nat_w2pas] run scoreboard players set #wp wz_nat 8\n"
    "execute if entity @s[tag=wz_nat_wderriere] run scoreboard players set #wp wz_nat 5\n"
    "execute if entity @s[tag=wz_nat_wfonce] if score @s wz_nat_wf matches 0..1 run scoreboard players set #wp wz_nat 9\n"
    "execute if entity @s[tag=wz_nat_wfonce] if score @s wz_nat_wf matches 2..3 run scoreboard players set #wp wz_nat 10\n"
    "execute if entity @s[tag=wz_nat_wbond] run scoreboard players set #wp wz_nat 6\n")

fn["w2_refaire"] = (
    "# reconstruit les squelettes des wendigos (forêt, antre) : après une mise à jour du modèle ou de ses os\n"
    "kill @e[type=item_display,tag=wz_nat_w2]\n"
    "scoreboard players reset @e[type=item_display,tag=wz_nat_wendigo] wz_nat_w2id\n"
    "scoreboard players reset @e[type=item_display,tag=wz_nat_antre_w] wz_nat_w2id\n"
    'tellraw @s {"text":"Squelettes des wendigos reconstruits.","color":"gold"}\n')

for k, v in fn.items():
    open(F + k + ".mcfunction", "w").write(v)
os.makedirs(DP + "/data/minecraft/tags/function", exist_ok=True)
json.dump({"values": ["wz_nature:w2_tick"]}, open(DP + "/data/minecraft/tags/function/tick.json", "w"))


def lire(f):
    return open(F + f + ".mcfunction").read()


def ecrire(f, s):
    open(F + f + ".mcfunction", "w").write(s)


# l'ancien rendu disparaît : le pilote et ses anciens yeux ne portent plus de modèle
s = lire("wendigo_image")
s = "\n".join(l for l in s.split("\n") if "item replace" not in l)
ecrire("wendigo_image", s)
for f in ("wendigo_apparaitre", "wendigo_poser_derriere", "antre_wendigo_repas"):
    s = lire(f)
    s = s.replace(',item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:nature_wendigo"}}', "")
    s = s.replace(',item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:nature_wendigo_yeux"}}', "")
    ecrire(f, s)
s = lire("antre_wendigo_repas")
if "wz_nat_w2bond" not in s:
    ecrire("antre_wendigo_repas", s.rstrip("\n") + "\ntag @e[type=item_display,tag=wz_nat_antre_w] remove wz_nat_w2bond\n")
ecrire("antre_yeux_maj", "# (squelette articulé : les yeux sont portés par la tête) anciens yeux retirés\n"
                         "kill @e[type=item_display,tag=wz_nat_antre_yeux]\n")
s = lire("wendigo_marche")
if "w2pas" not in s:
    s = s.replace("tag @s remove wz_nat_wvite\n",
                  "# foulée : alterne la jambe d'appui à chaque pas\n"
                  "execute if entity @s[tag=wz_nat_w2pas] run tag @s add wz_nat_w2pas_x\n"
                  "tag @s[tag=!wz_nat_w2pas_x] add wz_nat_w2pas\n"
                  "tag @s[tag=wz_nat_w2pas_x] remove wz_nat_w2pas\n"
                  "tag @s remove wz_nat_w2pas_x\n"
                  "tag @s remove wz_nat_wvite\n", 1)
    ecrire("wendigo_marche", s)
s = lire("antre_condamne")
if "w2bond" not in s:
    a = "execute if score @s wz_nat_at matches 5 at @s run playsound minecraft:entity.ravager.roar"
    assert a in s
    s = s.replace(a, "execute if score @s wz_nat_at matches 5 run tag @e[type=item_display,tag=wz_nat_antre_w] add wz_nat_w2bond\n" + a, 1)
    ecrire("antre_condamne", s)
# apparitions fugaces (hallucinations, panique, saisie à la porte) : le nouveau wendigo, figé dans une pose
import re
def statue(f, pose, tags, vr):
    s = lire(f)
    lignes = []
    fait = False
    for l in s.split("\n"):
        if '"wozorfoz:nature_wendigo"' in l or '"wozorfoz:nature_wendigo_yeux"' in l:
            if not fait:
                pre = l[:l.index("summon")]
                pre = pre[:-4] if pre.endswith("run ") else pre
                m = re.match(r"summon item_display (\S+ \S+ \S+)", l[len(pre):])
                lignes.append(f"{pre}positioned {m.group(1)} run function wz_nature:w2_statue_{pose} {{tags:'{tags}',vr:{vr}}}"
                              if pre else f"execute positioned {m.group(1)} run function wz_nature:w2_statue_{pose} {{tags:'{tags}',vr:{vr}}}")
                fait = True
            continue
        lignes.append(l)
    ecrire(f, "\n".join(lignes))
statue("hallu_poser", "debout", '"wz_hallu","wz_nat_hallu","wz_nat_hallu_neuf"', 3)
statue("panique_un", "bond", '"wz_hallu","wz_nat_panique","wz_nat_panique_neuf"', 2)
statue("porte_saisir", "saisir", '"wz_nat_wtemp","wz_nat_wneuf_t"', 2)

s = lire("load")
if "wz_nat_w2x" not in s:
    s = s.rstrip("\n") + "\n" + "".join(f"scoreboard objectives add wz_nat_w2{k} dummy\n" for k in ("p", "x", "y", "z", "r"))
    ecrire("load", s)
print("pilotage ok :", len(fn), "fonctions")
