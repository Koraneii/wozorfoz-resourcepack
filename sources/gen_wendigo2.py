"""Wendigo articulé (refonte) : un modèle par os + poses en matrices de transformation d'entité.
python3 gen_wendigo2.py <assets wozorfoz> <datapack wz_nature décompressé>"""
import sys, json, os
import numpy as np
import wendigo_os as wo
from poses_wendigo import POSES, ajuster

A, DP = sys.argv[1], sys.argv[2]
F = DP + "/data/wz_nature/function/"
# --- nouveau modèle (Halloween 2027) : wendigo_v2 « mélange givre / charogne », textures 64 px de textures_v2
import wendigo_v2 as w2, textures_v2 as t2
from PIL import Image
parts = w2.construire(w2.MELANGE)
parts["bassin"] = []
for o, (par, _) in list(wo.OS.items()):                     # articulations du nouveau modèle
    wo.OS[o] = (par, tuple(float(v) for v in w2.PIVOTS[o]))
plat = [e for o in wo.OS for e in parts[o]]
t2.densifier(plat)                                           # UV plus serrées = plus de détail
yeux = [e for e in parts["tete"] if any(f["texture"] == "#oeil" for f in e["faces"].values())]
parts["tete"] = [e for e in parts["tete"] if e not in yeux]
TX = t2.generer(A + "/textures/item/nature/wendigo_bois_sombre.png")
os.makedirs(A + "/textures/item/nature/w2", exist_ok=True)
utilisees = {f["texture"][1:] for e in plat for f in e["faces"].values()}
for n in utilisees:
    Image.fromarray(TX[n]).save(f"{A}/textures/item/nature/w2/{n}.png")
# l'œil brille avec les shaders labPBR (carte _s : émission dans l'alpha)
Image.open(A + "/textures/item/nature/wendigo_oeil_s.png").save(f"{A}/textures/item/nature/w2/oeil_s.png")
D = {"fixed": {"translation": [0, 16, 0], "scale": [3, 3, 3]}, "gui": {"rotation": [10, -120, 0], "scale": [0.45, 0.45, 0.45]},
     "ground": {"scale": [0.3, 0.3, 0.3]}}
d = {"textures": {n: f"wozorfoz:item/nature/w2/{n}" for n in sorted(utilisees)}, "display": D}
d["textures"]["particle"] = "wozorfoz:item/nature/w2/peau_cendre"
OS_VISIBLES = [o for o in wo.OS if parts[o]]
json.dump({"credit": "Empire Consulaire de Wozorfoz", "textures": {"oeil": "wozorfoz:item/nature/w2/oeil", "particle": "wozorfoz:item/nature/w2/oeil"},
           "elements": yeux, "display": D}, open(f"{A}/models/item/nature/wendigo2_yeux.json", "w"))
json.dump({"model": {"type": "minecraft:model", "model": "wozorfoz:item/nature/wendigo2_yeux"}}, open(f"{A}/items/nature_wendigo2_yeux.json", "w"))

for o in OS_VISIBLES:
    m = {"credit": "Empire Consulaire de Wozorfoz", "textures": d["textures"], "elements": parts[o], "display": d["display"]}
    json.dump(m, open(f"{A}/models/item/nature/wendigo2_{o}.json", "w"))
    json.dump({"model": {"type": "minecraft:model", "model": f"wozorfoz:item/nature/wendigo2_{o}"}},
              open(f"{A}/items/nature_wendigo2_{o}.json", "w"))

# repère : modèle (px) -> entité (blocs) : rotation 180° autour de y (affichage « fixed »), échelle 3/16 autour du centre, +1 bloc
Ry = np.diag([-1.0, 1.0, -1.0, 1.0])
S = np.diag([3 / 16, 3 / 16, 3 / 16, 1.0])
T8 = np.eye(4); T8[:3, 3] = -8
T1 = np.eye(4); T1[1, 3] = 1.0
AM = T1 @ Ry @ S @ T8
AMi = np.linalg.inv(AM)


def matrice(G):
    M = AM @ G @ AMi
    return "[" + ",".join(f"{v:.5f}f" for v in M.flatten()) + "]"


fn = {}
for nom, pose in POSES.items():
    W, _ = wo.poser(ajuster(pose, parts, wo.poser), parts)
    for duree in (2, 4, 10, 20):
        s = f"# pose « {nom} » du wendigo articulé (en tant que n'importe quel os, exécuté sur tout le squelette #w2)\n"
        for o in OS_VISIBLES:
            s += (f"execute as @e[type=item_display,tag=wz_nat_w2_{o}] if score @s wz_nat_w2id = #w2 wz_nat run data merge entity @s "
                  f"{{start_interpolation:0,interpolation_duration:{duree},transformation:{matrice(W[o])}}}\n")
        fn[f"w2_pose_{nom}_{duree}"] = s
    # statue (apparitions fugaces : hallucinations, panique, saisie à la porte) : squelette complet figé dans la pose,
    # créé d'un coup ; macro : tags = liste des tags (texte SNBT), vr = distance d'affichage
    s = (f"# wendigo figé dans la pose « {nom} » à la position et au lacet du contexte\n"
         f"# function wz_nature:w2_statue_{nom} {{tags:'\"tag1\",\"tag2\"',vr:2}}\n")
    for o in OS_VISIBLES + ["yeux"]:
        m = matrice(W["tete" if o == "yeux" else o])
        lum = "brightness:{sky:15,block:15}," if o == "yeux" else ""
        s += (f'$summon item_display ~ ~ ~ {{Tags:[$(tags)],item_display:"fixed",view_range:$(vr)f,{lum}transformation:{m},'
              f'item:{{id:"minecraft:paper",count:1,components:{{"minecraft:item_model":"wozorfoz:nature_wendigo2_{o}"}}}}}}\n')
    fn[f"w2_statue_{nom}"] = s

# création du squelette : tous les os au même endroit, même lacet (tête vers +x du modèle = vers l'avant)
cr = ("# (position et rotation du contexte = celles du wendigo) crée un wendigo articulé ; #w2 = son identifiant\n"
      "scoreboard players add #w2_suiv wz_nat 1\nscoreboard players operation #w2 wz_nat = #w2_suiv wz_nat\n")
for o in OS_VISIBLES:
    cr += (f'summon item_display ~ ~ ~ {{Tags:["wz_nat_w2","wz_nat_w2_{o}","wz_nat_w2_neuf"],item_display:"fixed",view_range:2f,'
           f'teleport_duration:6,item:{{id:"minecraft:paper",count:1,components:{{"minecraft:item_model":"wozorfoz:nature_wendigo2_{o}"}}}}}}\n')
cr += ('summon item_display ~ ~ ~ {Tags:["wz_nat_w2","wz_nat_w2_tete","wz_nat_w2_yeux","wz_nat_w2_neuf"],item_display:"fixed",view_range:2f,'
       'teleport_duration:6,brightness:{sky:15,block:15},item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"wozorfoz:nature_wendigo2_yeux"}}}\n'
       "execute as @e[type=item_display,tag=wz_nat_w2_neuf] run tp @s ~ ~ ~ ~ 0\n"
       "scoreboard players operation @e[type=item_display,tag=wz_nat_w2_neuf] wz_nat_w2id = #w2 wz_nat\n"
       "tag @e[type=item_display,tag=wz_nat_w2_neuf] remove wz_nat_w2_neuf\n"
       "function wz_nature:w2_pose_repos_4\n")
fn["w2_creer"] = cr

# essai : devant le joueur, la tête tournée vers lui ; enchaîne les poses toutes les 2 s puis disparaît
fn["w2_essai"] = ("# (test) wendigo articulé à 4 blocs devant toi, qui enchaîne ses poses (repas, morsure, arrachage, debout, bond)\n"
                  "kill @e[type=item_display,tag=wz_nat_w2_libre]\n"
                  "execute rotated ~ 0 positioned ^ ^0.5 ^4 facing entity @s feet rotated ~-90 0 run function wz_nature:w2_creer\n"
                  "scoreboard players operation #w2_essai wz_nat = #w2 wz_nat\n"
                  "scoreboard players set #w2_pas wz_nat 0\n"
                  "schedule function wz_nature:w2_essai_pas 30t replace\n")
SEQ = ["repas", "mache", "repas", "mache", "morsure", "arrache", "morsure", "arrache", "repas", "debout", "bond", "debout", "course_a", "course_b", "repos"]
# #w2 est réécrit à chaque tick par les wendigos pilotés (antre, forêt) : on revise le squelette d'essai
p = "scoreboard players operation #w2 wz_nat = #w2_essai wz_nat\nscoreboard players add #w2_pas wz_nat 1\n"
for i, n in enumerate(SEQ, 1):
    dur = 4 if n in ("morsure", "bond") else 10
    p += f"execute if score #w2_pas wz_nat matches {i} run function wz_nature:w2_pose_{n}_{dur}\n"
p += (f"execute if score #w2_pas wz_nat matches ..{len(SEQ)} run schedule function wz_nature:w2_essai_pas 40t replace\n"
      f"execute if score #w2_pas wz_nat matches {len(SEQ) + 1}.. run kill @e[type=item_display,tag=wz_nat_w2_libre]\n")
fn["w2_essai_pas"] = p
for k, v in fn.items():
    open(F + k + ".mcfunction", "w").write(v)
l = open(F + "load.mcfunction").read()
if "wz_nat_w2id" not in l:
    open(F + "load.mcfunction", "w").write(l.rstrip("\n") + "\nscoreboard objectives add wz_nat_w2id dummy\n")
print(len(OS_VISIBLES), "os,", len(fn), "fonctions")
