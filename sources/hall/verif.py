import json
from collections import deque
G={tuple(map(int,k.split(','))):b.split('[')[0] for k,b in json.load(open('blocs.json')).items()}
F={tuple(map(int,k.split(','))):b for k,b in json.load(open('blocs.json')).items()}
lib=lambda p:p not in G
# marche : 2 blocs de haut, sol plat à y=1
def marche(dep,interdit=lambda x,z:False):
    v={dep:0};q=deque([dep])
    while q:
        x,z=q.popleft()
        for a,b in((1,0),(-1,0),(0,1),(0,-1)):
            n=(x+a,z+b)
            if n in v or not(-4<=n[0]<=124 and -3<=n[1]<=54) or interdit(*n): continue
            if lib((n[0],1,n[1])) and lib((n[0],2,n[1])): v[n]=v[(x,z)]+1; q.append(n)
    return v
nef=lambda x,z:-2<=x<=101 and 12<=z<=39
dehors=lambda x,z:x<-19 or z<-2 or z>53 or x>113
import re
def marche3(dep,interdit=lambda x,y,z:False):
    """Marche réelle : montée d'un bloc par les escaliers, chute de 1."""
    v={dep:0};q=deque([dep])
    plein=lambda x,y,z:(x,y,z) in G
    while q:
        x,y,z=q.popleft()
        for a,b in((1,0),(-1,0),(0,1),(0,-1)):
            for h in(0,1,-1):
                n=(x+a,y+h,z+b)
                if n in v or interdit(*n) or not(-35<n[0]<120 and -14<n[2]<66): continue
                if plein(*n) or plein(n[0],n[1]+1,n[2]) or not plein(n[0],n[1]-1,n[2]): continue
                if h==1 and ("stairs" not in F[(n[0],n[1]-1,n[2])] or plein(x,y+2,z)): continue
                if "wall" in F[(n[0],n[1]-1,n[2])]: continue
                v[n]=v[(x,y,z)]+1;q.append(n)
    return v
v=marche3((-10,1,25),lambda x,y,z:y!=1 or nef(x,z) or dehors(x,z) or (z>=38 and x<0))
print("expo : vestibule > nord > fond > sud > sortie, sans la nef :",v.get((5,1,52)),"pas à plat")
a=marche3((-26,1,25))
print("depuis dehors : nef",(50,1,25) in a,"; tribune nord",(20,11,8) in a,"; tribune sud",(20,11,44) in a,"; passerelle",(-4,11,25) in a,"; tribune est",(106,11,25) in a,"; sortie scène",(5,1,54) in a)
print("points hauts atteints :",max(p[1] for p in a))
O={(x,y,z) for x in(-19,-18) for y in range(1,9) for z in range(18,34)}|{(x,y,z) for x in(112,113,114) for y in range(1,7) for z in range(20,32)}|{(x,y,z) for x in range(2,10) for y in range(1,8) for z in(52,53)}
w={(50,2,25)};q=deque(w);f=None
while q and not f:
    p=q.popleft()
    for d in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
        n=tuple(i+j for i,j in zip(p,d))
        if n in w or n in G or n in O: continue
        w.add(n);q.append(n)
        if not(-26<n[0]<115 and -11<n[2]<62 and 0<=n[1]<95):
            f=n;break
print("fuite :",f,"volume",len(w))
if f:
    par={(50,2,25):None};q=deque(par)
    while q:
        p=q.popleft()
        if p==f: break
        for d in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
            n=tuple(i+j for i,j in zip(p,d))
            if n in par or n in G or n in O or not(-30<n[0]<120 and -14<n[2]<66 and 0<=n[1]<99): continue
            par[n]=p;q.append(n)
    c=[];p=f
    while p: c.append(p);p=par[p]
    print(c[::-1][::4][-22:])
h=lambda x,z:next(y for y in range(1,99) if (x,y,z) in G)-1
print("hauteurs : nef",h(17,25),"bas-côté",h(20,6),"vestibule",h(-12,25),"fond",h(107,25),"; coupole",next(y for y in range(45,99) if (51,y,25) in G)-1)
print("lumière :",[b for b in set(G.values()) if any(k in b for k in("lantern","torch","lamp","light"))])
