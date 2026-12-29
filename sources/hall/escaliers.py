"""Contrôle des formes au demi-bloc : trous et ergots dans les arcs, symétrie nord-sud et est-ouest."""
import json
from collections import Counter,defaultdict
G={tuple(map(int,k.split(','))):b for k,b in json.load(open('blocs.json')).items()}
FAC={"east":(1,0),"west":(-1,0),"south":(0,1),"north":(0,-1)}; GA={"east":"north","north":"west","west":"south","south":"east"}
def occ(b):
    if b is None: return frozenset()
    n=b.split('[')[0]; P=dict(q.split('=') for q in b[b.index('[')+1:-1].split(',')) if '[' in b else {}
    T=[(i,j,l) for i in(0,1) for j in(0,1) for l in(0,1)]
    if n.endswith('_slab'): return frozenset(t for t in T if t[1]==(P['type']=='top'))
    if n.endswith('_stairs'):
        f=FAC[P['facing']]; g=FAC[GA[P['facing']]]; h=P['half']=='top'; s=P['shape']; r=set()
        for t in T:
            a,c=t[0]*2-1,t[2]*2-1; av=a*f[0]+c*f[1]>0; ga=a*g[0]+c*g[1]>0
            q={"straight":av,"outer_left":av and ga,"outer_right":av and not ga,"inner_left":av or ga,"inner_right":av or not ga}[s]
            if (t[1]==1)==h or q: r.add(t)
        return frozenset(r)
    if n.endswith(('_pane','_wall')) or n=='iron_bars': return frozenset({'mince'})
    return frozenset(T)
O={p:occ(b) for p,b in G.items()}
plein=lambda X,Y,Z:((X&1),(Y&1),(Z&1)) in O.get((X>>1,Y>>1,Z>>1),())
part={p for p,b in G.items() if '_stairs' in b or '_slab' in b}
# ergot : demi-cube qui a du vide au-dessus ET au-dessous, et un seul appui horizontal, au bord d'un arc
erg=[];trou=[]
for p in part:
    for (i,j,l) in O[p]:
        X,Y,Z=p[0]*2+i,p[1]*2+j,p[2]*2+l
        v=[plein(X+a,Y,Z+c) for a,c in((1,0),(-1,0),(0,1),(0,-1))]
        if not plein(X,Y+1,Z) and not plein(X,Y-1,Z) and sum(v)<=1: erg.append(p)
for p in part|{(x,y-1,z) for x,y,z in part}:
    for i in(0,1):
        for l in(0,1):
            for j in(0,1):
                X,Y,Z=p[0]*2+i,p[1]*2+j,p[2]*2+l
                if not plein(X,Y,Z) and 'mince' not in O.get(p,()) and plein(X,Y+1,Z) and plein(X,Y-1,Z): trou.append(p)
print("ergots",len(set(erg)),"fentes d'un demi-bloc",len(set(trou)))
zone=lambda p:(p[0]//12*12,p[1]//6*6,"nef" if 12<=p[2]<=39 else "côté")
for nom,L in(("ergots",erg),("fentes",trou)):
    c=Counter((p[1],G.get(p,'air').split('[')[0]) for p in set(L)); print(nom,c.most_common(14))
sy=lambda p:(p[0],p[1],51-p[2]); mir=lambda o,ax:frozenset(((1-t[0],t[1],t[2]) if ax=='x' else (t[0],t[1],1-t[2])) if t!='mince' else t for t in o)
ns=[p for p in O if O[p]!=mir(O.get(sy(p),frozenset()),'z')]; eo=[p for p in O if 0<=p[0]<=99 and O[p]!=mir(O.get((99-p[0],p[1],p[2]),frozenset()),'x')]
print("asymétries nord-sud",len(ns),Counter((p[0]//10*10,p[1]//10*10) for p in ns).most_common(8)); print("asymétries est-ouest dans la nef",len(eo),Counter((p[0]//10*10,p[1]//10*10) for p in eo).most_common(8))
json.dump([list(p) for p in set(erg)|set(trou)],open('defauts.json','w'))
