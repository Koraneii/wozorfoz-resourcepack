"""Boîte à outils : pose symétrique, formes au demi-bloc (escaliers, dalles), raccords automatiques des vitres, murets et escaliers."""
import math,itertools,nbtlib
from nbtlib import tag as T
G={}; hyp=math.hypot
AIR="air"
STD="shape=straight,waterlogged=false]"
def esc(b,f,haut=False,forme="straight"): return f"{b}_stairs[facing={f},half={'top' if haut else 'bottom'},shape={forme},waterlogged=false]"
def dal(b,t="bottom"): return f"{b}_slab[type={t},waterlogged=false]"
def s(x,y,z,b): G[(x,y,z)]=b
def g(x,y,z): return G.get((x,y,z),AIR)
def tour(b): 
    for a,c in(("DEH","north"),("DED","south")): b=b.replace(a,c)
    return b
def m(x,y,k,b):
    s(x,y,26-k,b.replace("DEH","north").replace("DED","south")); s(x,y,25+k,b.replace("DEH","south").replace("DED","north"))
def M(x0,x1,y0,y1,k0,k1,b):
    for x in range(x0,x1+1):
        for y in range(y0,y1+1):
            for k in range(k0,k1+1): m(x,y,k,b(x,y,k) if callable(b) else b)
# ---- formes au demi-bloc
FAC={"east":(1,0),"west":(-1,0),"south":(0,1),"north":(0,-1)}
def _oct(f):
    return frozenset((i,j,l) for i in(0,1) for j in(0,1) for l in(0,1) if f(i*2-1,j,l*2-1))
GAUCHE={"east":"north","north":"west","west":"south","south":"east"}
FORMES=[(_oct(lambda a,b,c:True),"plein"),(_oct(lambda a,b,c:b==0),"dalle_b"),(_oct(lambda a,b,c:b==1),"dalle_h")]
for h in(0,1):
    for f,(fx,fz) in FAC.items():
        gx,gz=FAC[GAUCHE[f]]
        av=lambda a,c,fx=fx,fz=fz:a*fx+c*fz>0
        ga=lambda a,c,gx=gx,gz=gz:a*gx+c*gz>0
        for nom,t in(("straight",lambda a,c,av=av,ga=ga:av(a,c)),("outer_left",lambda a,c,av=av,ga=ga:av(a,c) and ga(a,c)),("outer_right",lambda a,c,av=av,ga=ga:av(a,c) and not ga(a,c)),
                     ("inner_left",lambda a,c,av=av,ga=ga:av(a,c) or ga(a,c)),("inner_right",lambda a,c,av=av,ga=ga:av(a,c) or not ga(a,c))):
            FORMES.append((_oct(lambda a,b,c,t=t,h=h:b==h or t(a,c)),(f,h==1,nom)))
CACHE={}
def ajuste(occ):
    """Forme la plus proche de l'occupation demandée (8 demi-cubes), ou None."""
    if occ not in CACHE:
        best=(len(occ)-.1,None)                      # à égalité, on garde un bloc plutôt que rien
        for o,n in FORMES:
            d=len(o^occ)+(0 if n in("plein","dalle_b","dalle_h") else .01)
            if d<best[0]: best=(d,n)
        CACHE[occ]=best[1]
    return CACHE[occ]
# matière : bloc plein, racine des escaliers, racine des dalles
MAT={"quartz":("smooth_quartz","smooth_quartz","smooth_quartz"),"sable":("smooth_sandstone","smooth_sandstone","smooth_sandstone"),"cuivre":("waxed_oxidized_cut_copper",)*3,
     "tuile":("deepslate_tiles","deepslate_tile","deepslate_tile"),"brique":("quartz_bricks","quartz","quartz")}
def forme(x,y,z,mat,f):
    occ=frozenset((i,j,l) for i in(0,1) for j in(0,1) for l in(0,1) if f(x+i*.5-.25,y+j*.5-.25,z+l*.5-.25)); n=ajuste(occ)
    if n is None: return None
    a,b,c=MAT[mat]
    return a if n=="plein" else dal(c) if n=="dalle_b" else dal(c,"top") if n=="dalle_h" else esc(b,n[0],n[1],n[2])
def F(xs,ys,zs,mat,f,vide=False):
    """Remplit une zone avec la forme f(x,y,z) ; vide : seulement là où il n'y a rien."""
    for x in xs:
        for y in ys:
            for z in zs:
                if vide and g(x,y,z)!=AIR: continue
                b=forme(x,y,z,mat,f)
                if b: s(x,y,z,b)
DZ=lambda z:abs(z-25.5); DX=lambda x:abs(x-49.5)
def ks(a,b): return [26-k for k in range(a,b+1)]+[25+k for k in range(a,b+1)]
def anneau(R):
    """Cercle d'une case, continu par les côtés : les vitres s'y raccordent sans trou. Renvoie des écarts (a,b) en demi-entiers."""
    n=int(R)+2; dans=lambda a,b:hyp(a,b)<R
    c=[i+.5 for i in range(-n,n)]
    return [(a,b) for a in c for b in c if dans(a,b) and any(not dans(a+i,b+j) for i in(-1,0,1) for j in(-1,0,1))]
# ---- raccords, comme le jeu les ferait
def raccords():
    fam=lambda b:b.split("[")[0]
    partiel=("_slab","_stairs","_wall","_pane","iron_bars","_grate","glass","_fence","lightning_rod","_trapdoor","_carpet","_button","chain")
    OPP={"east":"west","west":"east","north":"south","south":"north"}
    def pleine(b,vers):                              # face pleine du voisin, côté « vers »
        n=fam(b)
        if n==AIR: return False
        if n.endswith("_stairs"): return f"facing={vers}" in b and "shape=outer" not in b
        if n=="glass" or n.endswith("_stained_glass") or n.endswith("_grate"): return True
        return not n.endswith(partiel)
    mince=lambda b:fam(b).endswith("_pane") or fam(b)=="iron_bars"
    neuf={}
    for (x,y,z),b in G.items():
        n=fam(b)
        if mince(b) or n.endswith("_wall"):
            c={}
            for d,(a,e) in FAC.items():
                v=g(x+a,y,z+e); vn=fam(v)
                c[d]=mince(v) or vn.endswith("_wall") or pleine(v,OPP[d])
            if n.endswith("_wall"):
                h=g(x,y+1,z); hn=fam(h); droit=(c["east"] and c["west"] and not c["north"] and not c["south"]) or (c["north"] and c["south"] and not c["east"] and not c["west"])
                plein_h=pleine(h,"north") or hn.endswith("_slab") or hn.endswith("_stairs")
                up=not droit or hn.endswith("_wall") or (plein_h and not droit)
                neuf[(x,y,z)]=f"{n}[east={'low' if c['east'] else 'none'},north={'low' if c['north'] else 'none'},south={'low' if c['south'] else 'none'},up={'true' if up else 'false'},waterlogged=false,west={'low' if c['west'] else 'none'}]"
            else: neuf[(x,y,z)]=f"{n}[east={str(c['east']).lower()},north={str(c['north']).lower()},south={str(c['south']).lower()},waterlogged=false,west={str(c['west']).lower()}]"
        elif n.endswith("_stairs") and "shape=straight" in b and b not in FIXES:
            p=dict(q.split("=") for q in b[b.index("[")+1:-1].split(",")); f=p["facing"]; h=p["half"]
            def lire(d):
                a,e=FAC[d]; v=g(x+a,y,z+e)
                return dict(q.split("=") for q in v[v.index("[")+1:-1].split(",")) if fam(v).endswith("_stairs") else None
            axe=lambda d:d in("east","west")
            def libre(d): q=lire(d); return q is None or q["facing"]!=f or q["half"]!=h
            q=lire(f); sh="straight"
            if q and q["half"]==h and axe(q["facing"])!=axe(f) and libre(OPP[q["facing"]]): sh="outer_left" if q["facing"]==GAUCHE[f] else "outer_right"
            else:
                q=lire(OPP[f])
                if q and q["half"]==h and axe(q["facing"])!=axe(f) and libre(q["facing"]): sh="inner_left" if q["facing"]==GAUCHE[f] else "inner_right"
            if sh!="straight": neuf[(x,y,z)]=b.replace("shape=straight","shape="+sh)
    G.update(neuf); return len(neuf)
FIXES=set()
def sauver(nom,titre,pied):
    xs,ys,zs=zip(*G); x0,x1,y0,y1,z0,z1=min(xs),max(xs),min(ys),max(ys),min(zs),max(zs); W,H,L=x1-x0+1,y1-y0+1,z1-z0+1
    pal={"minecraft:air":0}; data=[]
    for y in range(y0,y1+1):
        for z in range(z0,z1+1):
            for x in range(x0,x1+1):
                b=G.get((x,y,z)); b="minecraft:"+(b or AIR); i=pal.setdefault(b,len(pal))
                while i>127: data.append((i&127)-128); i>>=7
                data.append(i)
    sch=T.Compound({"Version":T.Int(3),"DataVersion":T.Int(4554),"Width":T.Short(W),"Height":T.Short(H),"Length":T.Short(L),"Offset":T.IntArray([x0-pied[0],y0-pied[1],z0-pied[2]]),
      "Metadata":T.Compound({"Name":T.String(titre),"WorldEdit":T.Compound({"Version":T.String("7.4.4"),"EditingPlatform":T.String("enginehub:bukkit"),"Origin":T.IntArray([0,0,0]),"Platforms":T.Compound({})})}),
      "Blocks":T.Compound({"Palette":T.Compound({k:T.Int(v) for k,v in pal.items()}),"Data":T.ByteArray(data),"BlockEntities":T.List[T.Compound]([])})})
    nbtlib.File({"Schematic":sch},gzipped=True).save(nom); print(nom,W,H,L,len(G),"blocs",len(pal),"états")
