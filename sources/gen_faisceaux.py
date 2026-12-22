"""Faisceaux de lumière du concert : cônes translucides qui se dissolvent vers le bout (teintés par la couleur de l'objet).

faisceau       : lyres et PAR — halo qui s'élargit et cœur plus clair
faisceau_laser : trait fin, constant, qui ne s'efface que sur le dernier tiers
Le modèle part du centre (z = 8) vers z = 32, soit 1,5 bloc : l'entité l'étire à la longueur voulue.
"""
import json, os
import numpy as np
from PIL import Image
NS="wozorfoz"; A=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"pack","assets",NS)
N=128; rng=np.random.default_rng(9)

def tex(nom, alpha):
    """Dégradé le long de v. Sous 11 % d'opacité, le jeu n'affiche rien : la fin est faite de pixels de plus en plus rares."""
    im=np.zeros((N,N,4),np.uint8); im[...,:3]=255
    for v in range(N):
        a=alpha((v+.5)/N)
        ligne=np.full(N,a) if a>=.16 else np.where(rng.random(N)<a/.16,.16,0)
        im[v,:,3]=np.round(ligne*255)
    os.makedirs(f"{A}/textures/item/faisceau",exist_ok=True)
    Image.fromarray(im).save(f"{A}/textures/item/faisceau/{nom}.png")
    Image.fromarray(im.transpose(1,0,2)).save(f"{A}/textures/item/faisceau/{nom}_t.png")   # même dégradé, le long de u

def boites(tx, largeur, n):
    """n tronçons le long de z ; largeur(t) en pixels de modèle."""
    out=[]
    for i in range(n):
        t0,t1=i/n,(i+1)/n; w=largeur((t0+t1)/2)/2; g0,g1=round(16*t0,4),round(16*t1,4)
        f=lambda uv,t:{"uv":uv,"texture":t,"tintindex":0}
        out.append({"from":[round(8-w,4),round(8-w,4),round(8+24*t0,4)],"to":[round(8+w,4),round(8+w,4),round(8+24*t1,4)],"shade":False,"light_emission":15,
          "faces":{"up":f([0,g0,16,g1],f"#{tx}"),"down":f([0,g1,16,g0],f"#{tx}"),"west":f([g0,0,g1,16],f"#{tx}_t"),"east":f([g1,0,g0,16],f"#{tx}_t")}})
    return out

def ecrire(nom, textures, elements):
    m={"credit":"Empire Consulaire de Wozorfoz","textures":{**{k+s:f"{NS}:item/faisceau/{v}{s}" for k,v in textures.items() for s in("","_t")},"particle":f"{NS}:item/faisceau/{next(iter(textures.values()))}"},
       "elements":elements,"display":{"fixed":{"rotation":[0,0,0],"translation":[0,0,0],"scale":[1,1,1]}}}
    os.makedirs(f"{A}/models/item/faisceau",exist_ok=True)
    json.dump(m,open(f"{A}/models/item/faisceau/{nom}.json","w"),separators=(",",":"))
    json.dump({"model":{"type":"minecraft:model","model":f"{NS}:item/faisceau/{nom}","tints":[{"type":"minecraft:dye","default":16777215}]}},open(f"{A}/items/{nom}.json","w"),indent=1)

lisse=lambda x:(lambda y:y*y*(3-2*y))(min(1,max(0,x)))
tex("halo",lambda t:.42*(1-t)**1.25)
tex("coeur",lambda t:.80*(1-t)**1.6)
tex("laser",lambda t:.85*(1-lisse((t-.55)/.45)))
ecrire("faisceau",{"c":"coeur","h":"halo"},boites("c",lambda t:3.2+4*t,14)+boites("h",lambda t:6+10*t,14))
ecrire("faisceau_laser",{"l":"laser"},boites("l",lambda t:16,1))

if __name__=="__main__":
    # contrôle : sur chaque face, l'opacité lue dans la texture doit suivre z
    from render_mc import face_corners
    for nom in("faisceau","faisceau_laser"):
        for e in json.load(open(f"{A}/models/item/faisceau/{nom}.json"))["elements"]:
            for face,fd in e["faces"].items():
                u0,v0,u1,v1=fd["uv"]; t="_t" in fd["texture"]
                for (x,y,z),(u,v) in zip(face_corners(e["from"],e["to"],face),((u0,v0),(u1,v0),(u0,v1))):
                    assert abs((u if t else v)/16-(z-8)/24)<1e-3,(nom,face)
    print("dégradés dans le bon sens")
