"""Parvis du hall : se colle depuis le même point que le bâtiment. x de -92 à -34, devant la façade."""
import math,json,random
from outils import *
import outils
rnd=random.Random(2018)
FE,LI,PA_,PD="polished_deepslate","smooth_stone","polished_andesite","polished_diorite"
FEU=lambda n:f"{n}[distance=1,persistent=true,waterlogged=false]"
X0,X1=-92,-34; K=45; PX=-74                          # centre de la place ronde
HERBE="grass_block[snowy=false]"
def melange(rec,x,z,e=4):
    u=rnd.random()*sum(q for _,q in rec)
    for n,q in rec:
        u-=q
        if u<0: return n
PAVE=[(PA_,40),("andesite",18),("stone",14),(LI,28)]; CLAIR=[(PD,60),("diorite",18),(LI,22)]; ALLEE=[("andesite",30),("stone",26),("cobblestone",16),("stone_bricks",28)]
M(X0,X1,-1,-1,1,K,"dirt"); M(X0,X1,0,0,1,K,lambda x,y,k:"moss_block" if rnd.random()<.1 else HERBE)
def bande(xa,xb,ka,kb,rec,bord=FE):
    for x in range(xa,xb+1):
        for k in range(ka,kb+1): m(x,0,k,bord if bord and k in(ka,kb) and k>1 else melange(rec,x,k))
# allée d'honneur, esplanade devant la façade, allées latérales
for x in range(X0,X1+1):
    for k in range(1,8): m(x,0,k,FE if k==7 or (x-PX)%8==0 or k==3 else melange(CLAIR if k<3 else PAVE,x,k))
for x in range(-41,X1+1):
    for k in range(1,41): m(x,0,k,FE if x==-41 or (k-3)%8==0 else melange(PAVE,x,k))
bande(X0,-41,28,31,ALLEE,"stone_bricks")
for xa in(-88,): 
    for x in range(xa,xa+3):
        for k in range(8,29): m(x,0,k,melange(ALLEE,x,k))
# place ronde : l'engrenage en pierre sombre, cerclé d'un filet orange
for x in range(PX-14,PX+15):
    for k in range(1,16):
        d=hyp(x-PX,k-.5); t=(math.degrees(math.atan2(x-PX,k-.5))-18)%36; t=min(t,36-t)
        if d>=13.6: continue
        b=FE if d>=12.6 or 10.9<=d<11.4 else "orange_terracotta" if 11.4<=d<12.6 and False else melange(PAVE,x,k) if d>=11.4 else (melange([(FE,75),("deepslate_tiles",25)],x,k) if d<2 or 4<=d<7 or (7<=d<9.6 and t<9) else melange(CLAIR,x,k))
        m(x,0,k,b)
# bassins : miroir d'eau devant la façade
XA,XB,KA,KB=-60,-45,11,20
for x in range(XA-1,XB+2):
    for k in range(KA-1,KB+2):
        if XA<=x<=XB and KA<=k<=KB:
            lum=(x-XA)%5==2 and (k-KA) in(2,7); m(x,-1,k,"sea_lantern" if lum else melange([("dark_prismarine",45),("deepslate_tiles",35),("prismarine_bricks",20)],x,k)); m(x,0,k,"water[level=0]")
        else:
            m(x,0,k,"stone_bricks"); f="east" if x==XA-1 else "west" if x==XB+1 else None
            coin=x in(XA-1,XB+1) and k in(KA-1,KB+1)
            m(x,1,k,"chiseled_stone_bricks" if coin else dal("polished_diorite"))
            if coin: m(x,2,k,"andesite_wall"); m(x,3,k,dal("polished_diorite"))
for c in(15,16):                                     # vasque au milieu
    for x in(-53,-52): m(x,-1,c,"stone_bricks"); m(x,0,c,"stone_bricks"); m(x,1,c,"chiseled_stone_bricks"); m(x,2,c,PD)
for x in range(-54,-50):
    for c in range(14,18):
        if x in(-53,-52) and c in(15,16): m(x,3,c,"water[level=0]"); continue
        f="east" if x==-54 else "west" if x==-51 else None
        if f and c in(14,17): m(x,3,c,dal("polished_diorite","top"))
        elif f: m(x,3,c,esc("polished_diorite",{"east":"west","west":"east"}[f] if False else f,True))
        else: m(x,3,c,esc("polished_diorite","DED" if c==17 else "DEH",True))
# parterres aux couleurs de l'Empire, haies
def fleurs(xa,xb,k):
    for x in range(xa,xb+1): m(x,0,k,HERBE); m(x,1,k,"red_tulip" if k%2 else "orange_tulip")
for k in(8,9): fleurs(-60,-45,k)
for k in(22,23): fleurs(-60,-45,k)
for x in range(-61,-43): m(x,0,24,HERBE); m(x,1,24,FEU("azalea_leaves" if rnd.random()<.6 else "flowering_azalea_leaves"))
# arbres taillés en deux rangs, de part et d'autre de l'allée latérale
def arbre(x,k):
    for y in range(1,6): m(x,y,k,"oak_log[axis=y]")
    m(x,0,k,"rooted_dirt")
    for a in range(-2,3):
        for c in range(-2,3):
            for y in range(5,10):
                e=abs(a)==2 and abs(c)==2; bout=y in(5,9)
                if (a,c)==(0,0) and y==5: continue
                if e or (bout and (abs(a)==2 or abs(c)==2)): continue
                m(x+a,y,k+c,FEU("oak_leaves" if rnd.random()<.72 else "azalea_leaves"))
for x in range(-83,-43,8):
    arbre(x,35)
    if x>-62 or x<-88: arbre(x,26) if False else None
    if not(-90<x<-60): arbre(x,26)
for x in(-83,-75,-67): arbre(x,24)
for x in range(-87,-43,8):                           # bancs entre les arbres, tournés vers l'allée
    for a in(0,1): m(x+a,0,33,"stone_bricks"); m(x+a,1,33,esc("dark_oak","DEH"))
    for a,f in((-1,"east"),(2,"west")): m(x+a,1,33,f"dark_oak_trapdoor[facing={'west' if a<0 else 'east'},half=bottom,open=true,powered=false,waterlogged=false]")
# lampadaires
def lampe(x,k,h=4):
    m(x,0,k,"stone_bricks"); m(x,1,k,"chiseled_stone_bricks")
    for y in range(2,2+h): m(x,y,k,"polished_deepslate_wall")
    m(x,2+h,k,"polished_deepslate_wall"); m(x,3+h,k,dal("polished_deepslate"))
    for c in(k-1,k+1): m(x,2+h,c,"polished_deepslate_wall"); m(x,1+h,c,"lantern[hanging=true,waterlogged=false]")
for x in(-90,-63,-43): lampe(x,9)
for x in(-83,-65): lampe(x,16) if False else None
for x in(-79,-63,-47): lampe(x,29+3,3) if False else None
for x in(-91,-71,-55,-39): lampe(x,27)
for x in(-39,): lampe(x,9)
# clôture d'entrée : muret, piliers, deux pylônes coiffés de cuivre
for k in range(10,K+1):
    if 27<=k<=32: continue
    m(X0,0,k,"stone_bricks"); m(X0,1,k,"stone_bricks" if (k-10)%6 else "chiseled_stone_bricks"); m(X0,2,k,"andesite_wall" if (k-10)%6 else PD)
    if (k-10)%6==0: m(X0,3,k,dal("polished_diorite"))
for x in range(X0,X1+1): m(x,1,K,FEU("oak_leaves")); m(x,2,K,FEU("oak_leaves" if rnd.random()<.7 else "azalea_leaves"))
for x in range(X0-0,X0+3):
    for k in(9,10,11):
        for y in range(0,9):
            a=x-X0-1; c=k-10; ang=abs(a)==1 and abs(c)==1
            m(x,y,k,FE if y==0 else PD if ang or y in(1,8) else melange([("stone_bricks",50),("andesite",20),("stone",18),("cracked_stone_bricks",12)],x,k))
for x in range(X0-0,X0+3):
    for k in(9,10,11): m(x,9,k,dal("polished_diorite"))
m(X0+1,9,10,"waxed_oxidized_cut_copper"); m(X0+1,10,10,"lantern[hanging=false,waterlogged=false]")
for x,f in((X0,"east"),(X0+2,"west")): pass
for p in [p for p,b in G.items() if b==AIR]: del G[p]
# herbes folles
for x in range(X0,X1+1):
    for k in range(1,K):
        for z in(26-k,25+k):
            if g(x,0,z)==HERBE and g(x,1,z)==AIR and rnd.random()<.09: s(x,1,z,"short_grass")
raccords()
sauver("hall-parvis.schem","Hall, parvis",(-38,1,25))
json.dump({f"{x},{y},{z}":b for (x,y,z),b in G.items()},open("parvis.json","w"))
