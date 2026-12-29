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

def tex(nom, alpha, seuil=.16):
    """Dégradé le long de v. Sous 11 % d'opacité, le jeu n'affiche rien : la fin est faite de pixels de plus en plus rares."""
    im=np.zeros((N,N,4),np.uint8); im[...,:3]=255
    for v in range(N):
        a=alpha((v+.5)/N)
        ligne=np.full(N,a) if a>=seuil else np.where(rng.random(N)<a/.16,.16,0)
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

# ---- version « bloc » des cônes : le jeu superpose bien les blocs translucides aux écrans de cartes, pas les objets.
# Un bloc ne se teinte pas : une couleur = une vitre teintée. On redessine l'état « isolée et sous l'eau », quasi inexistant
# dans une construction ; tous les autres états gardent leurs modèles d'origine.
COULEURS={"white":0xFFFFFF,"red":0xFF2020,"orange":0xFF8010,"yellow":0xFFE020,"lime":0x40FF40,"green":0x10A020,"cyan":0x20E8FF,
          "light_blue":0x60B0FF,"blue":0x2848FF,"purple":0x9A30FF,"magenta":0xFF30E0,"pink":0xFF80C0}

def B():
    d=os.path.join(os.path.dirname(A),"minecraft","blockstates"); os.makedirs(d,exist_ok=True)
    return d

def bloc_double(c, m, seule, sauf, et, dossier):
    """Vitre dont deux états sont redessinés : « isolée et sous l'eau » (faisceau de scène) et « en croix et sous l'eau »
    (cône doux des façades, WzFacade)."""
    croix={"north":"true","east":"true","south":"true","west":"true","waterlogged":"true"}
    pas_croix={"OR":[{k:"false"} for k in croix]}
    cote=lambda d:{"AND":[d,pas_croix]}
    parts=[{"when":seule,"apply":{"model":f"{NS}:block/faisceau/{c}"}},{"when":croix,"apply":{"model":f"{NS}:block/faisceau/doux_{c}"}},
      {"when":{"AND":[sauf,pas_croix]},"apply":m("post")},
      {"when":cote({"north":"true"}),"apply":m("side")},{"when":cote({"east":"true"}),"apply":m("side",90)},
      {"when":cote({"south":"true"}),"apply":m("side_alt")},{"when":cote({"west":"true"}),"apply":m("side_alt",90)},
      {"when":et({"north":"false"}),"apply":m("noside")},{"when":et({"east":"false"}),"apply":m("noside_alt")},{"when":et({"south":"false"}),"apply":m("noside_alt",90)},{"when":et({"west":"false"}),"apply":m("noside",270)}]
    json.dump({"multipart":parts},open(f"{dossier}/{c}_stained_glass_pane.json","w"),indent=1)

def bloc(c, rvb, elements=None, textures=("halo","coeur")):
    T=f"{A}/textures/block/faisceau"; os.makedirs(T,exist_ok=True); os.makedirs(f"{A}/models/block/faisceau",exist_ok=True)
    for t in[t+s for t in textures for s in("","_t")]:
        im=np.array(Image.open(f"{A}/textures/item/faisceau/{t}.png")); im[...,:3]=[(rvb>>16)&255,(rvb>>8)&255,rvb&255]
        Image.fromarray(im).save(f"{T}/{t}_{c}.png")
    els=json.loads(json.dumps(elements or boites("c",lambda t:3.2+4*t,14)+boites("h",lambda t:6+10*t,14)))
    for e in els:
        # axe du cône à l'origine du bloc, 2 blocs de long : aucune translation, le faisceau reste collé à la lyre en mouvement
        for k in("from","to"): x,y,z=e[k]; e[k]=[round(x-8,4),round(y-8,4),round((z-8)*32/24,4)]
        for f in e["faces"].values(): f.pop("tintindex")
    json.dump({"textures":{**{k+s:f"{NS}:block/faisceau/{v}{s}_{c}" for k,v in zip("hc",textures) for s in("","_t")},"particle":f"minecraft:block/{c}_stained_glass"},
               "ambientocclusion":False,"elements":els},open(f"{A}/models/block/faisceau/{c}.json","w"),separators=(",",":"))
    m=lambda n,y=0:{"model":f"minecraft:block/{c}_stained_glass_pane_{n}",**({"y":y} if y else {})}
    seule={"north":"false","east":"false","south":"false","west":"false","waterlogged":"true"}
    sauf={"OR":[{"waterlogged":"false"},{"north":"true"},{"east":"true"},{"south":"true"},{"west":"true"}]}
    et=lambda d:{"AND":[d,sauf]}
    if c in COULEURS: return bloc_double(c,m,seule,sauf,et,B())
    parts=[{"when":seule,"apply":{"model":f"{NS}:block/faisceau/{c}"}},{"when":sauf,"apply":m("post")},
      {"when":{"north":"true"},"apply":m("side")},{"when":{"east":"true"},"apply":m("side",90)},{"when":{"south":"true"},"apply":m("side_alt")},{"when":{"west":"true"},"apply":m("side_alt",90)},
      {"when":et({"north":"false"}),"apply":m("noside")},{"when":et({"east":"false"}),"apply":m("noside_alt")},{"when":et({"south":"false"}),"apply":m("noside_alt",90)},{"when":et({"west":"false"}),"apply":m("noside",270)}]
    json.dump({"multipart":parts},open(f"{B()}/{c}_stained_glass_pane.json","w"),indent=1)
for c,v in COULEURS.items(): bloc(c,v)
# ---- poursuite : pas un volume, mais deux plans croisés dont la texture dessine un cône aux bords flous
def plaque(nom, alpha, elements, c, rvb=0xFFF4DC):
    """alpha(u, v) de 0 à 1 ; écrit la texture, sa transposée et le modèle, dans l'état « isolée et sous l'eau » de la vitre c."""
    im=np.zeros((N,N,4),np.uint8); im[...,:3]=[(rvb>>16)&255,(rvb>>8)&255,rvb&255]
    for v in range(N):
        for u in range(N): im[v,u,3]=round(255*max(0,alpha((u+.5)/N,(v+.5)/N)))
    T=f"{A}/textures/item/faisceau"
    Image.fromarray(im).save(f"{T}/{nom}.png"); Image.fromarray(im.transpose(1,0,2)).save(f"{T}/{nom}_t.png")
    bloc(c,rvb,elements,(nom,))
f=lambda uv,t:{"uv":uv,"texture":t,"tintindex":0}
def cone_doux(u,v):
    l=.035+.30*v                                  # demi-largeur du voile
    return .21*(1-lisse(v/.8))*np.exp(-((u-.5)/l)**2)
# coordonnées avant recentrage (8 = axe, z de 8 à 32)
plaque("poursuite",cone_doux,[
  {"from":[0,8,8],"to":[16,8,32],"shade":False,"light_emission":15,"faces":{"up":f([0,0,16,16],"#h"),"down":f([0,16,16,0],"#h")}},
  {"from":[8,0,8],"to":[8,16,32],"shade":False,"light_emission":15,"faces":{"west":f([0,0,16,16],"#h_t"),"east":f([16,0,0,16],"#h_t")}}],"light_gray")
def rond(u,v):
    r=np.hypot(u-.5,v-.5)*2
    return .40*(1-lisse((r-.62)/.36))
plaque("tache",rond,[{"from":[0,8,2],"to":[16,8,14],"shade":False,"light_emission":15,"faces":{"up":f([0,0,16,16],"#h")}}],"brown")

# ---- façades : départ de faisceau court, huit plans croisés sans tronçons ni arêtes, dans chaque couleur.
# Le jeu n'affiche rien sous 10 % d'opacité : chaque paire de plans s'arrête à une distance différente, le bout se fond ainsi par paliers.
FORCES=(.36,.17,.26,.21)
def cone_facade(c, rvb):
    k=lambda uv,t:{"uv":uv,"texture":t}
    tx={"particle":f"minecraft:block/{c}_stained_glass"}; els=[]
    for i,force in enumerate(FORCES):
        im=np.zeros((N,N,4),np.uint8); im[...,:3]=[(rvb>>16)&255,(rvb>>8)&255,rvb&255]
        for v in range(N):
            for u in range(N):
                x,y=(u+.5)/N,(v+.5)/N
                im[v,u,3]=round(255*force*(1-y)**1.1*np.exp(-((x-.5)/(.07+.26*y))**2)*(1-lisse((abs(x-.5)-.42)/.08)))
        for s,a in(("",im),("_t",im.transpose(1,0,2))):
            Image.fromarray(a).save(f"{A}/textures/block/faisceau/doux{i}{s}_{c}.png"); tx[f"p{i}{s}"]=f"{NS}:block/faisceau/doux{i}{s}_{c}"
    for j,a in enumerate((-45,-22.5,0,22.5,45,-22.5,0,22.5)):
        i=j%4                     # deux plans perpendiculaires partagent la même force
        if j<5: e={"from":[-8,0,0],"to":[8,0,32],"faces":{"up":k([0,0,16,16],f"#p{i}"),"down":k([0,16,16,0],f"#p{i}")}}
        else: e={"from":[0,-8,0],"to":[0,8,32],"faces":{"west":k([0,0,16,16],f"#p{i}_t"),"east":k([16,0,0,16],f"#p{i}_t")}}
        e.update(shade=False,light_emission=15)
        if a: e["rotation"]={"origin":[0,0,0],"axis":"z","angle":a}
        els.append(e)
    json.dump({"textures":tx,"ambientocclusion":False,"elements":els},open(f"{A}/models/block/faisceau/doux_{c}.json","w"),separators=(",",":"))
for c,v in COULEURS.items(): cone_facade(c,v)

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
