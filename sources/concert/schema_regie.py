"""Régie de façade pour la fosse : estrade de 2 blocs, structure alu, toit, trois meubles. L'opérateur regarde +z (sud)."""
import sys, json, gzip, nbtlib
from nbtlib import tag as T
sys.path.insert(0,'/home/claude/wozorfoz-resourcepack/sources')
W,H,L=13,9,9
G={}; E=[]
def s(x,y,z,b): G[(x,y,z)]=b
AIR="minecraft:air"; M="minecraft:"
BAR=M+"barrier[waterlogged=false]"
def pose(modele,x,y,z,lacet=0,pitch=0,tags=(),dy=0.0,nom=None,barriere=True,k=1.0,tapis=False):
    """Objet de scène au centre du bloc (x,y,z), comme le datapack : lacet 0 = l'avant de l'objet vers le nord."""
    if barriere: s(x,y,z,BAR)
    h=y+.5+dy-(.9375 if tapis else 0)
    E.append((modele,(x+.5,h,z+.5),(lacet,pitch),["wz_sc_obj",f"wz_sc_{nom or modele}",*tags,*(["wz_sc_tapis"] if tapis else [])],k))
# --- estrade : z 2..8, deux blocs de haut, façades gris / noir comme la scène
for x in range(W):
    for z in range(2,L):
        bord=x in(0,W-1) or z in(2,L-1)
        s(x,0,z,M+("black_terracotta" if bord else "smooth_stone"))
        s(x,1,z,M+(("gray_terracotta" if (x+z)%3 else "black_terracotta") if bord else "smooth_stone"))
        s(x,2,z,M+"gray_carpet")
for x in (0,W-1):
    for z in(2,L-1): s(x,1,z,M+"black_terracotta")
# --- escalier arrière, au milieu
for x in(5,6,7):
    st=lambda: M+"polished_blackstone_stairs[facing=south,half=bottom,shape=straight,waterlogged=false]"
    s(x,0,0,st()); s(x,0,1,M+"black_terracotta"); s(x,1,1,st())
# --- garde-corps
def grille(x,y,z,**c):
    d={k:"true" if c.get(k) else "false" for k in("east","north","south","west")}
    s(x,y,z,M+"iron_bars["+",".join(f"{k}={v}" for k,v in d.items())+",waterlogged=false]")
for z in range(3,L-1):
    for x in(0,W-1): grille(x,2,z,north=1,south=1)
for x in range(1,W-1):
    if x not in(5,6,7): grille(x,2,2,east=x!=4,west=x!=8)
# --- quatre poteaux alu (poutres de 4 blocs dressées) et cadre du toit
for x in(0,W-1):
    for z in(2,L-1):
        pose("poutre_4",x,2,z,0,-90,nom="poutre_4"); 
        for y in(3,4,5): s(x,y,z,BAR)
        pose("poutre_angle",x,6,z)
for z in(2,L-1):                                   # le long de x : 11 blocs = 4 + 4 + 1 + 1 + 1
    pose("poutre_4",1,6,z,-90); pose("poutre_4",5,6,z,-90)
    for x in(9,10,11): pose("poutre_1",x,6,z,-90)
for x in(0,W-1):                                   # le long de z : 5 blocs
    pose("poutre_4",x,6,3,0); pose("poutre_1",x,6,7,0); pose("poutre_1",x,6,6,0) if False else None
for x in range(W):                                 # toit de toile noire, débordant d'un liseré gris
    for z in range(2,L):
        s(x,7,z,M+("gray_wool" if x in(0,W-1) or z in(2,L-1) else "black_wool"))
# --- garde-corps avant
for x in range(1,W-1): grille(x,2,L-1,east=1,west=1)
# --- meubles, face à la scène (sud) : l'avant du modèle vers +z = lacet 180. Leur barrière est au niveau du meuble (pas de
# tapis dessous) : elle s'arrête à 1 bloc, juste sous le pupitre, qui reste cliquable.
pose("console_lumiere",3,2,7,180); pose("table_regie",6,2,7,180); pose("console_son",9,2,7,180)
for x in(1,11):
    pose("poursuite",x,2,7,180)
    pose("optique_poursuite",x,2,7,180,tags=("wz_sc_partie","wz_sc_optique"),nom="poursuite",barriere=False)
for x in(2,4,5,7,8,10): s(x,2,7,BAR)
# --- sièges des deux opérateurs, flight cases au fond
for x in(3,9): s(x,2,5,M+"polished_blackstone_stairs[facing=north,half=bottom,shape=straight,waterlogged=false]")
for x in(1,3,9,11): pose("flight_case",x,2,3)
for x in(1,11): pose("flight_case",x,2,3,dy=.64,barriere=False)
for x in range(1,W-1):                             # sol assorti au tapis là où il n'y en a pas
    s(x,1,7,M+"gray_wool")
    if x in(1,3,9,11): s(x,1,3,M+"gray_wool")
# --- lumière douce sous le toit (invisible)
for x in(3,6,9): s(x,5,5,M+"light[level=7,waterlogged=false]")

def entite(m,p,r,tags,k):
    f=lambda *v:T.List[T.Float]([T.Float(q) for q in v])
    d=T.Compound({"Tags":T.List[T.String]([T.String(t) for t in tags]),"Rotation":f(*r),"item_display":T.String("fixed"),"view_range":T.Float(4),
      "transformation":T.Compound({"left_rotation":f(0,0,0,1),"right_rotation":f(0,0,0,1),"translation":f(0,0,0),"scale":f(k,k,k)}),
      "item":T.Compound({"id":T.String("minecraft:paper"),"count":T.Int(1),"components":T.Compound({"minecraft:item_model":T.String("wozorfoz:"+m)})})})
    return T.Compound({"Id":T.String("minecraft:item_display"),"Pos":T.List[T.Double]([T.Double(q) for q in p]),"Data":d})
pal={AIR:0}; data=bytearray()
for y in range(H):
    for z in range(L):
        for x in range(W):
            i=pal.setdefault(G.get((x,y,z),AIR),len(pal)); assert i<128; data.append(i)
sch=T.Compound({"Version":T.Int(3),"DataVersion":T.Int(4554),"Width":T.Short(W),"Height":T.Short(H),"Length":T.Short(L),
  "Offset":T.IntArray([-6,0,1]),
  "Metadata":T.Compound({"Name":T.String("Regie de facade"),"WorldEdit":T.Compound({"Version":T.String("7.4.4"),"EditingPlatform":T.String("enginehub:bukkit"),"Origin":T.IntArray([0,0,0]),"Platforms":T.Compound({})})}),
  "Blocks":T.Compound({"Palette":T.Compound({k:T.Int(v) for k,v in pal.items()}),"Data":T.ByteArray([b for b in data]),"BlockEntities":T.List[T.Compound]([])}),
  "Entities":T.List[T.Compound]([entite(*e) for e in E])})
nbtlib.File({"Schematic":sch},gzipped=True).save("regie.schem")
print(len(pal),"blocs différents,",len(E),"objets,",sum(1 for v in G.values() if v!=AIR),"blocs")
