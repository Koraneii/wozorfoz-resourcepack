"""Hall des événements, version 7 : même volume que la 2, détail au demi-bloc, structure fine, or discret."""
import math,json
from collections import Counter
from outils import *
QZ="smooth_quartz";QB="quartz_bricks";CH="chiseled_quartz_block";PI="quartz_pillar[axis=y]";SA="smooth_sandstone";CS="cut_sandstone";CU="waxed_oxidized_cut_copper";GR="waxed_oxidized_copper_grate[waterlogged=false]"
OR="gold_block";VE="glass";PA="glass_pane";PO="orange_stained_glass_pane";TU="deepslate_tiles";FE="polished_deepslate";LI="smooth_stone";BAR="iron_bars";BRQ="brown_terracotta";MU="sandstone_wall";MD="diorite_wall"
YC=27.5; J=lambda x:int(abs(x-49.5)+.5)
def trav(x):                                         # 0 : appui ; 4 et 8 : meneaux ; None : croisée
    if x<0 or x>99 or 36<=x<=63: return None
    return x%12 if x<36 else (99-x)%12
XT=[x for x in range(100) if trav(x) is not None]
CTR=[6,18,30,69,81,93]                               # milieux des travées
def roue(a,b):
    d=hyp(a,b); t=(math.degrees(math.atan2(a,b))-18)%36; t=min(t,36-t)
    if d<1.2: return BRQ
    if d<2.5: return PO
    if d<4.1 or (d<5.4 and t<9): return BRQ
    return PO if d<5.4 else OR if d<6.3 else None
def corniche(xs,y,k,mat="smooth_quartz"):            # denticules, larmier, chéneau
    for x in xs: m(x,y,k,esc(mat,"DED",True) if x%2 else dal(mat,"top")); m(x,y+1,k,dal(mat))
def colonne(xa,xb,ka,kb,y0,y1,fut=PI):
    """Colonne avec base et chapiteau débordants, taillés dans des escaliers."""
    for x in range(xa,xb+1):
        for k in range(ka,kb+1):
            for y in range(y0,y1+1): m(x,y,k,fut)
            m(x,y0,k,QZ); m(x,y1,k,CH)
    for y,h in((y0,False),(y1,True)):
        for k in range(ka-1,kb+2):
            for x,f in((xa-1,"east"),(xb+1,"west")):
                if k>=1 and ka<=k<=kb: m(x,y,k,esc("smooth_quartz",f,h))
                elif k>=1: m(x,y,k,esc("smooth_quartz",f,h,{(True,"east"):"outer_right",(False,"east"):"outer_left",(True,"west"):"outer_left",(False,"west"):"outer_right"}[(k<ka,f)])) if False else m(x,y,k,dal("smooth_quartz","top" if h else "bottom"))
        for x in range(xa,xb+1):
            if ka>1: m(x,y,ka-1,esc("smooth_quartz","DEH",h))
            m(x,y,kb+1,esc("smooth_quartz","DED",h))
def poteau(x,k,y0,y1):                               # poteau intérieur d'un seul bloc
    for y in range(y0,y1+1): m(x,y,k,PI)
    m(x,y0,k,CH); m(x,y1,k,CH)
# ============ sols
def sol(x,y,k):
    o=trav(x)
    if k<=12:
        r=hyp(x-49.5,k-.5)
        if r<12.2:
            t=(math.degrees(math.atan2(x-49.5,k-.5))-18)%36; t=min(t,36-t)
            if r<2.2 or 4.6<r<7.6 or (7.6<=r<10.6 and t<9): return BRQ
            return FE if r>=11.2 else "orange_terracotta"
        if k==12 or k==4 or o==0 or x in(-1,36,63): return FE if k>=4 else LI
        if k<4: return QZ if (x+k)%2 else FE
        return "polished_andesite" if (x//2+k//2)%2 else LI
    if k in(13,14,26) or o==0: return FE
    return LI if (x//2+k//2)%2 else "polished_andesite"
M(-20,115,0,0,1,30,sol); M(-27,-13,0,0,27,36,FE); M(-27,-20,0,0,1,36,lambda x,y,k:FE if x in(-27,-21) or k%6==0 else LI)
# ============ murs latéraux
def plafond(y):
    for x in range(-16,112):
        for k in range(14,27):
            pout=trav(x)==0 or x in(-3,36,63,100); m(x,y,k,CS if k in(14,26) or pout else QZ)
            if k in(18,22) and not pout: m(x,y,k,CS)
plafond(9); M(-16,111,10,10,14,26,lambda x,y,k:FE if k in(14,26) or trav(x)==0 else LI); plafond(20); M(-16,111,21,21,14,28,TU)
for x in range(-16,113):
    o=trav(x); j=J(x); pil=o==0 or x in(-16,-3,36,63,100,112)
    for y in range(1,22): m(x,y,27,QB if y<9 else QZ); m(x,y,28,SA if y<20 else QZ)
    m(x,1,29,FE); m(x,2,29,FE); m(x,1,30,esc("polished_deepslate","DED"))
    if not pil:
        for y in(3,8,9,10,18,19,20,21): m(x,y,29,QZ)
        m(x,3,29,esc("smooth_quartz","DED")); m(x,10,30,dal("smooth_quartz")); m(x,9,30,esc("smooth_quartz","DED",True))
        m(x,19,29,("orange_terracotta","orange_terracotta","red_terracotta","yellow_terracotta")[x%4])
    corniche([x],20,30); m(x,22,29,MD); m(x,22,28,dal("deepslate_tile"))
for x in range(-16,113):
    if trav(x)==0 or x in(-16,-3,36,63,100,112):     # contreforts : un seul bloc de large, colonne engagée devant
        for y in range(1,22): m(x,y,29,QZ)
        for y in range(3,18): m(x,y,30,PI)
        m(x,1,30,FE); m(x,2,30,FE); m(x,3,30,CH); m(x,9,30,CH); m(x,17,30,CH); m(x,18,30,QZ); m(x,19,30,QZ); m(x,20,30,QZ); m(x,21,30,QZ)
        for e,f in((-1,"east"),(1,"west")): m(x+e,17,30,esc("smooth_quartz",f,True)); m(x+e,3,30,esc("smooth_quartz",f))
        m(x,22,29,QZ); m(x,22,30,CH); m(x,23,29,dal("smooth_quartz")); m(x,23,30,MU); m(x,24,30,dal("smooth_quartz"))
for c in CTR:                                        # niches cintrées, puis trois baies par travée
    zi=ks(29,29); nic=lambda X,Y,Z,c=c:hyp(X-c,max(0,Y-4.4))>=3.7
    F(range(c-5,c+6),range(4,9),zi,"quartz",nic); 
    for x in range(c-3,c+4): m(x,3,29,dal("smooth_quartz"))
    for q in(c-4,c,c+4):
        baie=lambda X,Y,Z,q=q:hyp(X-q,max(0,Y-16.4))>=1.55
        for k in(27,28): 
            for x in range(q-1,q+2):
                for y in range(12,19): m(x,y,k,AIR)
        F(range(q-1,q+2),range(12,19),ks(28,28),"quartz",baie)
        for x in range(q-1,q+2):
            for y in range(12,18): m(x,y,27,PA)
            m(x,18,27,QZ); m(x,11,28,QZ); m(x,11,29,MD)
    for q in(c-2,c+2,c-5,c+5):
        for y in range(12,18): m(q,y,29,MU)
        m(q,11,29,QZ); m(q,18,29,CH)
# ============ nef : poteaux d'un bloc, arcs surbaissés, tribune à colonnettes, claire-voie
for x in XT:
    o=trav(x)
    m(x,9,13,QZ); m(x,10,13,QZ); m(x,9,12,esc("smooth_quartz","DEH",True)); m(x,10,12,dal("smooth_quartz")); m(x,20,13,QZ); m(x,21,13,QZ); m(x,22,13,QZ)
    m(x,21,12,esc("smooth_quartz","DEH",True)); m(x,22,12,dal("smooth_quartz"))
    if o:
        m(x,11,13,MD)
        if o in(4,8):
            for y in range(12,18): m(x,y,13,MU)
            m(x,11,13,CH); m(x,18,13,CH)
        for y in range(23,27): m(x,y,13,MU if o in(4,8) else PA)
        m(x,23,13,CU) if False else None
        m(x,27,13,CU)
for c in CTR:
    F(range(c-5,c+6),range(5,9),ks(13,13),"quartz",lambda X,Y,Z:((X-c)/5.6)**2+(max(0,Y-3.4)/5.1)**2>=1)
    for q in(c-4,c,c+4): F(range(q-1,q+2),range(17,20),ks(13,13),"quartz",lambda X,Y,Z,q=q:hyp(X-q,max(0,Y-17.2))>=1.6)
for x in XT:
    if trav(x)==0:
        poteau(x,13,1,8); m(x,1,13,FE)
        for y in range(11,27): m(x,y,13,PI)
        for y in(11,19,22): m(x,y,13,CH)
        m(x,10,12,QZ); m(x,9,12,esc("smooth_quartz","DEH",True)); m(x,26,13,CH); m(x,27,13,CU)
        for e,f in((-1,"east"),(1,"west")):          # chapiteaux
            if g(x+e,8,13)==AIR: m(x+e,8,13,esc("smooth_quartz",f,True))
# ============ voûte : ossature en cuivre, une nervure par bloc de large
RN=lambda Y,Z:hyp(Y-YC,DZ(Z)); Z1=ks(1,16)
verre=[(y,z) for y in range(28,41) for z in Z1 if 12<=RN(y,z)<13]
pan=set()
for a in(28,58):
    q=min(((y,z) for y,z in verre if z<26),key=lambda c:abs(math.degrees(math.atan2(c[0]-YC,DZ(c[1])))-a)); pan|={q,(q[0],51-q[1])}
for x in XT:
    o=trav(x)
    if o==0: F([x],range(28,43),Z1,"cuivre",lambda X,Y,Z:11.3<=RN(Y,Z)<13.7)
    elif o in(4,8): F([x],range(28,42),Z1,"cuivre",lambda X,Y,Z:11.8<=RN(Y,Z)<13.05)
    else:
        for y,z in verre: s(x,y,z,GR if (y,z) in pan else VE)
        for y in(39,40,41):
            for k in(1,2): m(x,y,k,AIR)
    m(x,40,3,CU); m(x,41,3,CU if o in(0,4,8) else PA); m(x,42,3,CU if o in(0,4,8) else PA)
    m(x,43,4,esc("waxed_oxidized_cut_copper","DED")); m(x,43,3,CU); m(x,43,2,dal("waxed_oxidized_cut_copper","top")); m(x,44,2,esc("waxed_oxidized_cut_copper","DED")) if False else m(x,44,2,dal("waxed_oxidized_cut_copper")); m(x,43,1,CU); m(x,44,1,CU if o==0 else dal("waxed_oxidized_cut_copper"))
    if o==0: m(x,45,1,dal("waxed_oxidized_cut_copper"))
    if o in(1,2,3,5,6,7,9,10,11): m(x,43,2,VE)
for x in XT:                                         # arcs-boutants d'un bloc, courbe lissée
    if trav(x)==0:
        def ab(X,Y,Z):
            t=(DZ(Z)-13)/15.5
            if not 0<=t<=1: return False
            y0=20.8+8.4*math.sqrt(max(0,1-t*t)); return y0<=Y<y0+1.6+.8*t
        F([x],range(21,32),ks(14,29),"quartz",ab,vide=True)
# ============ croisée et transept
for x in range(36,64):
    j=J(x)
    for y in range(11,45):
        for k in range(12,29): 
            if j<=12 and not(y in(20,21) and k>=14 and False): m(x,y,k,AIR) if y>10 else None
    if j<=12: m(x,9,13,QZ); m(x,10,13,QZ); m(x,9,12,esc("smooth_quartz","DEH",True)); m(x,10,12,dal("smooth_quartz")); m(x,11,13,MD)
    if j==5: poteau(x,13,1,8); m(x,1,13,FE); m(x,11,13,CH)
F(range(38,62),range(5,9),ks(13,13),"quartz",lambda X,Y,Z:(DX(X)/4.05)**2+(max(0,Y-3.4)/5.1)**2>=1 and ((DX(X)-8.5)/3.55)**2+(max(0,Y-3.4)/5.1)**2>=1,vide=True)
for x in(36,37,62,63):                               # quatre piles composées, évidées aux angles
    for y in range(1,41):
        for k in(13,14): m(x,y,k,QZ if (x in(37,62))==(k==13) else (PI if y<28 else QZ))
    for k in(13,14):
        for y,b in((1,FE),(2,CH),(10,CH),(22,CH),(26,CH)): m(x,y,k,b)
    m(x,27,13,OR if x in(37,62) else QZ)
for x in range(35,65):
    j=J(x)
    if j==13:                                        # murs hauts du transept
        for k in range(15,28):
            for y in range(11,28): m(x,y,k,(QZ if y in(20,21,22) else MU if (k-15)%4==0 else PA) if y>=20 and y<27 else CU if y==27 else (AIR if 15<=k<=26 else QZ))
            if y: m(x,11,k,MD) if False else None
        for y in range(11,20): m(x,y,20,PI)
        m(x,11,20,CH); m(x,19,20,CH)
RT=lambda X,Y:hyp(DX(X),Y-YC)
for y in range(28,41):
    for x in range(34,66):
        for k in range(15,28):
            if 12<=RT(x,y)<13 and (k-15)%4: m(x,y,k,VE)
F(range(34,66),range(28,42),[z for k in(15,19,23) for z in ks(k,k)],"cuivre",lambda X,Y,Z:11.5<=RT(X,Y)<13.4)
F(range(34,66),range(28,43),ks(13,14),"quartz",lambda X,Y,Z:12<=RT(X,Y)<14.4); F(range(36,64),range(28,41),ks(13,13),"cuivre",lambda X,Y,Z:11.3<=RT(X,Y)<12,vide=True)
for x0 in(35,36,63,64): F([x0],range(28,43),Z1,"quartz",lambda X,Y,Z:12<=RN(Y,Z)<14.4,vide=False); F([x0],range(28,41),Z1,"cuivre",lambda X,Y,Z:11.3<=RN(Y,Z)<12,vide=True)
# pignons : vitres, meneaux en barreaux, rosace
def vitrail(a,y,bas):
    q=roue(a,y-32.5)
    if q: return q
    if y in(27,20): return QZ
    return MU if abs(a)+.5 in(4,9) else PA
for x in range(34,66):
    j=J(x); a=x-49.5
    for y in range(11,44):
        r=RT(x,y) if y>=28 else j-.5
        if r<12: 
            m(x,y,27,vitrail(a,y,12)); [m(x,y,k,AIR) for k in(28,29,30)]
            if y in(20,21): m(x,y,28,AIR)
        elif y>=20 or j==13: m(x,y,27,QZ)
F(range(33,67),range(11,45),ks(28,28),"quartz",lambda X,Y,Z:12<=(RT(X,Y) if Y>=27.5 else DX(X))<15)
F(range(33,67),range(11,45),ks(29,29),"sable",lambda X,Y,Z:13<=(RT(X,Y) if Y>=27.5 else DX(X))<14.2)
F(range(33,67),range(22,46),ks(30,30),"quartz",lambda X,Y,Z:13.2<=(RT(X,Y) if Y>=27.5 else DX(X))<15)
F(range(33,67),range(27,46),ks(28,29),"quartz",lambda X,Y,Z:14.2<=RT(X,Y)<15,vide=True)
for x in range(38,62): m(x,10,28,QZ); m(x,10,29,QZ); m(x,11,28,QZ); m(x,11,29,MD); m(x,10,30,dal("smooth_quartz"))
for x in(49,50): m(x,42,30,CH); m(x,43,30,CH); m(x,43,29,QZ); m(x,44,29,MU); m(x,45,29,dal("smooth_quartz"))
# pendentifs lissés, base carrée
R3=lambda X,Y,Z:math.sqrt((X-49.5)**2+(Z-25.5)**2+(Y-YC)**2); H=lambda X,Z:hyp(X-49.5,Z-25.5)
F(range(36,64),range(28,42),range(12,40),"sable",lambda X,Y,Z:DX(X)<13 and DZ(Z)<13 and 17.8<=R3(X,Y,Z)<19.6 and H(X,Z)>=12.2,vide=True)
for x in range(34,66):
    for k in range(1,17):
        j=J(x); c=max(j,k); h=hyp(j-.5,k-.5)
        for y in range(28,42):
            if c in(15,) and RN(y,26-k)>=14 and RT(x,y)>=14 and g(x,y,26-k)==AIR: m(x,y,k,QB if y<40 else QZ)
        if c<=15 and h>=12.4: m(x,41,k,SA if h<13.4 else QZ); m(x,42,k,QZ)
        if c==16 and j!=k: 
            f="DED" if k==16 else ("east" if x<49 else "west"); m(x,41,k,esc("smooth_quartz",f,True)); m(x,42,k,dal("smooth_quartz"))
        if c==15 and not(h<14.6): m(x,43,k,MD if min(j,k)<14 else CH)
        if j==15 and k==15: m(x,43,k,CH); m(x,44,k,CH); m(x,45,k,MU); m(x,46,k,MU); m(x,47,k,dal("smooth_quartz"))
# tambour : vitres et colonnettes
ang=lambda X,Z:math.degrees(math.atan2(Z-25.5,X-49.5))
def nerv(X,Z,larg,pas,dec=0): a=(ang(X,Z)+dec)%pas; a=min(a,pas-a); return a*math.pi/180*H(X,Z)<larg
A13=anneau(13.7)
for a,b in A13:
    x,z=int(49.5+a),int(25.5+b)
    for y in range(43,52): s(x,y,z,QZ if y in(43,51) else QZ if nerv(x,z,.75,18) else PA)
for x in range(33,67):
    for z in range(9,43):
        h=H(x,z)
        if 14.7<=h<15.9 and nerv(x,z,.62,18):        # colonnade du tambour
            for y in range(43,51): s(x,y,z,PI if y not in(43,50) else CH)
F(range(32,68),range(51,53),range(8,44),"quartz",lambda X,Y,Z:12.9<=H(X,Z)<(16.2 if Y>51.4 else 15.6)); F(range(32,68),range(41,43),range(8,44),"sable",lambda X,Y,Z:11.7<=H(X,Z)<12.4 and Y>41.5,vide=True)
for a,b in anneau(15.4): 
    x,z=int(49.5+a),int(25.5+b); s(x,53,z,CH if nerv(x,z,.62,18) else MD)
# coupole : verre, vingt nervures fines dont dix saillantes
E=lambda X,Y,Z:math.sqrt((H(X,Z)/13.9)**2+(max(0,Y-52.5)/19.5)**2)
for x in range(35,65):
    for z in range(11,41):
        for y in range(53,72):
            e=E(x,y,z)
            if .925<=e<1 and H(x,z)>=3: s(x,y,z,CU if nerv(x,z,.62,36) or (H(x,z)>7 and nerv(x,z,.55,36,18)) else GR if y in(59,65) else VE)   # nervures continues dans l'épaisseur du verre
F(range(34,66),range(53,73),range(10,42),"cuivre",lambda X,Y,Z:H(X,Z)>=2.8 and .97<=E(X,Y,Z)<1.05 and nerv(X,Z,.6,36),vide=True)
F(range(44,56),range(71,73),range(20,32),"cuivre",lambda X,Y,Z:2.6<=H(X,Z)<4.6)
for a,b in anneau(3.2):
    x,z=int(49.5+a),int(25.5+b)
    for y in range(72,78): s(x,y,z,QZ if abs(a)==abs(b) or y==77 else PA)
F(range(44,56),range(77,84),range(20,32),"cuivre",lambda X,Y,Z:math.sqrt((H(X,Z)/4.3)**2+(max(0,Y-77.6)/5)**2)<1 and Y>77.4)
for y in(83,84): m(49,y,1,OR); m(50,y,1,OR)
for y in range(85,96): s(50,y,25,BAR if y<93 else BAR)
for i in range(1,9):
    for y in range(90,96): s(50+i,y,25+(1 if i in(3,4,5) else 0),"orange_wool" if y in(91,94) else "red_wool")
# ============ pignons est et ouest de la nef
for x,dehors in((-1,-2),(100,101)):
    for z in Z1+ks(17,26):
        for y in range(1,22):
            s(x,y,z,QZ if y>8 else QB); s(dehors,y,z,QZ)
    for z in Z1:
        for y in range(20,44):
            r=RN(y,z) if y>=28 else DZ(z)
            if r<12 and y>=23: s(x,y,z,vitrail(z-25.5,y,20)); s(dehors,y,z,AIR)
            elif y<28 and DZ(z)<14: s(x,y,z,QZ); s(dehors,y,z,QZ)
    F([x],range(28,43),Z1,"quartz",lambda X,Y,Z:12<=RN(Y,Z)<14.4); F([dehors],range(23,44),Z1,"quartz",lambda X,Y,Z:12<=(RN(Y,Z) if Y>=27.5 else DZ(Z))<15)
    for y in range(28,41):
        for z in Z1:
            if 12<=RN(y,z)<13: s(x,y,z,QZ)
    for y in(40,41,42): 
        for k in(1,2,3): m(x,y,k,QZ)
    for k in(1,2,3,4): m(x,43,k,CU if k<4 else esc("waxed_oxidized_cut_copper","DED")); m(dehors,43,k,CU if k<4 else dal("waxed_oxidized_cut_copper"))
    for k in(1,2): m(x,44,k,dal("waxed_oxidized_cut_copper"))
    m(dehors,44,1,CH); m(dehors,45,1,MU); m(dehors,46,1,dal("smooth_quartz"))
    for k in(range(16,21) if x<0 else range(15,26)):
        for y in range(1,9): m(x,y,k,AIR); m(dehors,y,k,AIR)
    c=18 if x<0 else 20; w=2.6 if x<0 else 5.4
    F([x,dehors],range(5,9),ks(15,26),"quartz",lambda X,Y,Z:((DZ(Z)+.5-c)/w)**2+(max(0,Y-4)/4.6)**2>=1,vide=True)
    for k in range(16,25):
        for y in range(11,19): 
            if hyp(k-20,max(0,y-14.5))<4: m(x,y,k,AIR); m(dehors,y,k,AIR)
    F([x,dehors],range(11,20),ks(15,25),"quartz",lambda X,Y,Z:hyp(DZ(Z)+.5-20,max(0,Y-14.6))>=3.5,vide=True)
for x in(-2,-1):
    M(x,x,1,8,1,5,AIR); M(x,x,11,22,1,8,AIR)
F([-2,-1],range(5,9),ks(1,6),"quartz",lambda X,Y,Z:(DZ(Z)/5.2)**2+(max(0,Y-4)/4.7)**2>=1,vide=True)
F([-2,-1],range(11,23),ks(1,8),"quartz",lambda X,Y,Z:hyp(DZ(Z),max(0,Y-15.4))>=6.9,vide=True); M(-1,-1,11,11,1,7,MD)
for k in range(1,13):                                # mur de scène, plat
    for y in range(1,21): m(100,y,k,FE if y in(1,20) or k==12 else TU)
for x in(100,101): M(x,x,1,7,10,11,AIR)
M(-2,-2,23,28,1,12,lambda x,y,k:QZ if y>=26 else AIR)
# ============ extrémité est
for k in range(1,31):
    pil=k in(1,8,15,22,29); b0=112
    for y in range(1,22):
        m(b0,y,k,QZ); m(b0+1,y,k,SA if y<20 else QZ); m(b0+2,y,k,QZ if pil or y in(3,9,10,18,19,20,21) else AIR)
        if y<=2: m(b0+2,y,k,FE)
        if pil and 4<=y<=17: m(b0+2,y,k,PI)
    if pil: m(b0+2,17,k,CH); m(b0+2,9,k,CH); m(b0+2,4,k,CH); m(b0+3,1,k,FE); m(b0+3,20,k,QZ); m(b0+3,21,k,QZ)
    else: m(b0+3,20,k,esc("smooth_quartz","west",True) if k%2 else dal("smooth_quartz","top")); m(b0+3,21,k,dal("smooth_quartz")); m(b0+3,1,k,esc("polished_deepslate","west"))
    m(b0+3,10,k,dal("smooth_quartz")) if not pil else None
    m(b0+2,22,k,MD if not pil else CH); m(b0+1,22,k,dal("deepslate_tile")); 
    if pil: m(b0+2,23,k,MU); m(b0+2,24,k,dal("smooth_quartz"))
for c in(4.5,11.5,18.5,25.5):
    f=lambda X,Y,Z,c=c:hyp(DZ(Z)+.5-c,max(0,Y-15.5))>=2.1
    for k in range(int(c-1.5),int(c+2.5)):
        for y in range(12,18): m(112,y,k,PA); m(113,y,k,AIR); m(114,y,k,AIR)
    F([113,114],range(12,18),ks(int(c-2.5),int(c+3.5)),"quartz",f,vide=True)
    for k in range(int(c-2.5),int(c+3.5)): m(114,11,k,MD)
    if c>5: F([114],range(4,9),ks(int(c-2.5),int(c+3.5)),"quartz",lambda X,Y,Z,c=c:hyp(DZ(Z)+.5-c,max(0,Y-5.5))>=2.6,vide=True)
for x in(112,113,114): M(x,x,1,7,3,6,AIR)
F([112,113,114],range(1,8),ks(2,7),"quartz",lambda X,Y,Z:hyp(DZ(Z)+.5-4.5,max(0,Y-4.6))>=2.1,vide=True)
M(102,111,9,9,1,13,lambda x,y,k:CS if x in(102,106,111) or k%5==0 else QZ); M(102,111,10,10,1,13,LI); M(102,111,20,20,1,13,lambda x,y,k:CS if x in(102,106,111) or k%5==0 else QZ); M(101,113,21,21,1,13,TU)
# ============ vestibule
for x in range(-16,-2):
    for y in range(1,28): m(x,y,13,QZ if y>8 else QB); m(x,y,14,QZ)
    for k in range(1,13):
        m(x,27,k,SA); m(x,28,k,TU)
        if x in(-15,-9,-3) or k in(1,6,12): m(x,26,k,dal("smooth_quartz","top") if not(x in(-15,-9,-3) and k in(1,6,12)) else QZ)
    m(x,28,13,TU); m(x,28,14,TU); m(x,29,14,MD); m(x,25,12,esc("smooth_quartz","DEH",True)); m(x,9,12,esc("smooth_quartz","DEH",True)) ; m(x,10,12,dal("smooth_quartz"))
for x in(-15,-9):
    for y in range(1,26): m(x,y,12,PI)
    for y,b in((1,FE),(2,CH),(10,CH),(24,CH)): m(x,y,12,b)
for k in(13,14): M(-8,-4,1,7,k,k,AIR); M(-14,-10,11,18,k,k,AIR); M(-8,-4,11,18,k,k,AIR)
F(range(-8,-3),range(4,8),ks(13,14),"quartz",lambda X,Y,Z:hyp(X+6,max(0,Y-4.6))>=2.6,vide=True)
for c in(-12,-6): F(range(c-2,c+3),range(11,19),ks(13,14),"quartz",lambda X,Y,Z,c=c:hyp(X-c,max(0,Y-15.6))>=2.6,vide=True); M(c-2,c+2,11,11,13,13,MD) if c==-12 else None
for x in(-8,-7): m(x,11,13,MD)
M(-5,-3,9,9,1,12,lambda x,y,k:SA if x!=-5 else esc("smooth_quartz","east",True)); M(-5,-3,10,10,1,12,lambda x,y,k:LI if x!=-5 else FE); M(-5,-5,11,11,1,12,lambda x,y,k:CH if k in(1,6,12) else MD); M(-4,-3,11,14,12,12,AIR)
for i in range(10):                                  # escaliers des tribunes
    x=-14+i
    for k in range(23,27):
        for y in range(1,1+i): m(x,y,k,QZ)
        m(x,1+i,k,esc("smooth_quartz","east"))
        if i>=3: m(x,9,k,AIR) if i<8 else None; m(x,10,k,AIR) if i<9 else None
    if i>=3: m(x,11,22,MD)
    if i<9: m(x,2+i,22,MD); [m(x,y,22,QZ) for y in range(1,2+i)]
M(-12,-12,11,11,23,26,MD)
# ============ façade : ailes à colonnade
M(-20,-17,21,21,13,26,TU)
for k in range(13,27):
    for y in range(1,22): m(-17,y,k,QZ); m(-18,y,k,SA if 3<y<15 else QZ)
    m(-18,1,k,FE); m(-19,1,k,esc("polished_deepslate","east")); m(-18,16,k,("red_terracotta","orange_terracotta","yellow_terracotta","orange_terracotta")[k%4]); m(-18,17,k,("yellow_terracotta","orange_terracotta","red_terracotta","orange_terracotta")[k%4])
    m(-19,15,k,dal("smooth_quartz","top")); m(-19,18,k,dal("smooth_quartz","top"))
for c in(17,22):
    for k in(c-1,c,c+1):
        for y in range(4,15): m(-18,y,k,AIR); m(-17,y,k,PA)
        m(-17,14,k,QZ); m(-19,3,k,dal("smooth_quartz","top")); m(-18,3,k,QZ)
    F([-18],range(4,15),ks(c-1,c+1),"quartz",lambda X,Y,Z,c=c:hyp(DZ(Z)+.5-c,max(0,Y-12.4))>=1.55,vide=True)
    for k in(c-2,c+2):
        for y in range(4,13): m(-19,y,k,MU)
        m(-19,3,k,QZ); m(-19,13,k,CH)
for c in(14,19,24): colonne(-22,-21,c,c+1,2,18); M(-23,-20,1,1,c-1,c+2,FE)
for k in range(13,27):
    for x in range(-22,-17): m(x,19,k,QZ if x in(-22,-18) else SA); m(x,20,k,QZ); m(x,21,k,QZ if x<-20 else TU)
    m(-23,19,k,dal("smooth_quartz","top")); m(-23,20,k,QZ); m(-24,20,k,esc("smooth_quartz","east",True) if k%2 else dal("smooth_quartz","top")); m(-23,21,k,QZ); m(-24,21,k,dal("smooth_quartz"))
    m(-23,22,k,MD)
for c in(14,19,24):
    for k in(c,c+1): m(-23,22,k,CH); m(-23,23,k,dal("smooth_quartz"))
# pavillons d'angle
for k in range(27,37):
    for x in range(-25,-12):
        c=k in(27,36) or x in(-25,-13) or (x==-24 and not 29<=k<=34)
        for y in range(1,27):
            if c: m(x,y,k,FE if y==1 else QZ if y in(2,3,20,21,25,26) or (k in(27,36) and x in(-25,-13) and y%4<2) else SA)
            elif y in(9,20): m(x,y,k,CS)
        if not c: m(x,26,k,TU)
    if 29<=k<=34:
        for y in(22,23,24): m(-25,y,k,("orange_terracotta","red_terracotta","yellow_terracotta")[(k+y)%3])
for k in range(30,34):
    for y in range(3,18): m(-25,y,k,AIR); m(-24,y,k,AIR); m(-23,y,k,PA)
F([-25,-24],range(3,18),ks(30,33),"quartz",lambda X,Y,Z:hyp(DZ(Z)+.5-31.5,max(0,Y-14.6))>=2.05,vide=True)
for c in(28,34): colonne(-27,-26,c,c+1,2,18) if False else None
for k in(28,29,34,35):
    for y in range(2,20): m(-26,y,k,PI)
for c in(28,34):
    for k in(c,c+1): m(-26,1,k,FE); m(-27,1,k,esc("polished_deepslate","east")); m(-26,2,k,QZ); m(-27,2,k,esc("smooth_quartz","east")); m(-26,19,k,CH); m(-27,19,k,esc("smooth_quartz","east",True))
    for k,f in((c-1,"DEH"),(c+2,"DED")): m(-26,2,k,esc("smooth_quartz",f)); m(-26,19,k,esc("smooth_quartz",f,True))
for k in range(27,37):
    m(-26,20,k,QZ); m(-26,21,k,QZ); m(-27,20,k,dal("smooth_quartz","top")); m(-27,21,k,esc("smooth_quartz","east",True) if k%2 else dal("smooth_quartz","top")); m(-27,22,k,dal("smooth_quartz")); m(-26,22,k,dal("smooth_quartz"))
    m(-26,26,k,esc("smooth_quartz","east",True)); m(-26,27,k,dal("smooth_quartz")); m(-25,27,k,dal("smooth_quartz")) if k in(27,36) else None
    for x in range(-25,-12): m(x,27,k,TU if 28<=k<=35 and -24<=x<=-14 else dal("smooth_quartz"))
for x in range(-25,-12): m(x,26,37,esc("smooth_quartz","DED",True)); m(x,27,37,dal("smooth_quartz")); m(x,20,37,esc("smooth_quartz","DED",True)); m(x,21,37,dal("smooth_quartz")); m(x,1,37,esc("polished_deepslate","DED"))
KP=lambda Z:DZ(Z)+.5
hp=lambda X,Z:hyp(X+19,KP(Z)-31.5)
for x in range(-26,-11):                             # petites coupoles de cuivre, en escaliers et dalles
    for k in range(25,39):
        h=hyp(x+19,k-31.5); t=(math.degrees(math.atan2(k-31.5,x+19))%45); t=min(t,45-t)
        if 4.1<=h<5.1:
            for y in range(28,32): m(x,y,k,QZ if t<9 or y==31 else PA)
F(range(-26,-11),range(31,33),ks(25,38),"quartz",lambda X,Y,Z:3.6<=hp(X,Z)<5.9 and Y>31.4)
F(range(-26,-11),range(32,41),ks(25,38),"cuivre",lambda X,Y,Z:.78<=math.sqrt((hp(X,Z)/5.5)**2+(max(0,Y-31.6)/7.4)**2)<1 and Y>31.9,vide=True)
for k in(31,32): m(-19,39,k,CU); m(-19,40,k,MU)
m(-19,41,31,MU) if False else None
for k in(31,32): m(-19,41,k,dal("waxed_oxidized_cut_copper"))
# avant-corps : arche à cinq gradins, intrados lissé
for x,ray,mat in((-25,10,"quartz"),(-24,10,"sable"),(-23,9,"quartz"),(-22,9,"cuivre"),(-21,8,"quartz"),(-20,8,"sable"),(-19,8,"quartz"),(-18,8,"quartz"),(-17,8,"quartz")):
    M(x,x,1,28,1,12,AIR)
    for k in range(1,13):
        for y in range(1,29):
            r=hyp(k-.5,max(0,y-15.5))
            if r>=ray+1.3: m(x,y,k,FE if y==1 else QZ if y in(2,3) or y>23 or (k==12 and y%4<2) else SA)
    F([x],range(1,27),ks(1,12),mat,lambda X,Y,Z:hyp(DZ(Z),max(0,Y-15.5))>=ray,vide=True)
for k in range(1,9):
    for y in range(1,25):
        r=hyp(k-.5,max(0,y-15.5))
        if r>=8.5 or (r>=7.6 and g(-19,y,26-k)==QZ): continue
        q=roue(k-.5,y-15.5)
        b=(q or (MU if k in(5,) else PA)) if y>=10 else QZ if y==9 else (PI if y<8 else CH) if k in(3,7,8) else AIR
        m(-19,y,k,b)
    m(-20,9,k,esc("smooth_quartz","east",True)) if k<=7 else None; m(-20,10,k,dal("smooth_quartz")) if k<=7 else None
F([-19],range(6,9),ks(1,2),"quartz",lambda X,Y,Z:hyp(DZ(Z),max(0,Y-6.2))>=2.2,vide=True); F([-19],range(5,9),ks(4,6),"quartz",lambda X,Y,Z:hyp(KP(Z)-5,max(0,Y-6))>=1.6,vide=True)
# clef de voûte sculptée
for k in(1,2): m(-26,24,k,CH if k==1 else esc("smooth_quartz","DED",True)); m(-26,25,k,QZ)
for k in range(1,13):                                # entablement, attique
    for x in range(-25,-16):
        for y in(25,26,27): m(x,y,k,QZ)
        m(x,28,k,TU if x>-24 else QZ)
    m(-26,25,k,dal("smooth_quartz","top")) if k>2 else None; m(-26,26,k,SA if k<=8 else QZ); m(-26,27,k,QZ); m(-27,27,k,esc("smooth_quartz","east",True) if k%2 else dal("smooth_quartz","top")); m(-26,28,k,QZ); m(-27,28,k,dal("smooth_quartz"))
    for x in(-25,-24):
        for y in(29,30,31): m(x,y,k,QZ if y!=30 or k in(1,2,6,7,11,12) else SA)
    for x in range(-23,-16): m(x,29,k,dal("deepslate_tile"))
    m(-26,29,k,dal("smooth_quartz"))
R0=15.6; YP=24.2                                     # fronton cintré
F([-25,-24],range(32,41),ks(1,13),"quartz",lambda X,Y,Z:Y>=31.5 and hyp(DZ(Z),Y-YP)<R0)
F([-26],range(32,41),ks(1,13),"quartz",lambda X,Y,Z:Y>=31.5 and (R0-1.2<=hyp(DZ(Z),Y-YP)<R0+.4 or Y<32.4))
for k in range(1,11):
    for y in range(33,38):
        if hyp(k-.5,y-YP)<R0-1.8 and g(-25,y,26-k)==QZ: m(-25,y,k,SA)
for k in range(1,4):                                 # médaillon sobre, sans aile : oculus vitré
    for y in range(33,39):
        d=hyp(k-.5,y-35.4)
        if d<1.6: m(-26,y,k,AIR); m(-25,y,k,PO); m(-24,y,k,AIR)
F([-26],range(33,39),ks(1,4),"quartz",lambda X,Y,Z:1.5<=hyp(DZ(Z),Y-35.4)<2.5)
m(-25,40,1,CH); m(-25,41,1,MU); m(-25,42,1,dal("smooth_quartz"))
colonne(-29,-28,10,11,3,24); M(-30,-27,1,1,9,12,FE); M(-30,-27,2,2,9,12,lambda x,y,k:QZ if x in(-29,-28) and k in(10,11) else dal("smooth_quartz")); M(-30,-27,0,0,9,12,FE)
for k in(9,10,11,12):
    for x in range(-29,-26):
        for y in(25,26,27,28): m(x,y,k,QZ if y!=26 else SA) if k in(10,11) else None
    m(-30,27,k,esc("smooth_quartz","east",True)) if k in(10,11) else None; m(-30,28,k,dal("smooth_quartz")) if k in(10,11) else None
for k in(10,11):
    for x in(-29,-28): m(x,29,k,QZ); m(x,30,k,CH); m(x,31,k,dal("smooth_quartz"))
m(-28,31,10,QZ)
for y in range(32,42): m(-28,y,10,BAR)               # deux mâts et leurs drapeaux
for i in range(1,6):
    for y in range(37,42): m(-28-i,y,10,"orange_wool" if y in(38,40) else "red_wool")
for k in(9,12):
    for y in range(2,25): m(-26,y,k,PI if 3<y<23 else CH)
    m(-26,1,k,FE)
for x in range(1,12):                                # sortie vers la scène
    for z in range(52,56):
        for y in range(1,9): 
            if hyp(x-6,max(0,y-4))<4.2: s(x,y,z,AIR)
F(range(1,12),range(1,9),range(52,56),"quartz",lambda X,Y,Z:hyp(X-6,max(0,Y-4.2))>=3.55,vide=True)
for x in range(-16,113):                             # soubassement : bloc plein sous les parties pleines, sinon une encoche
    for z in(26-29,25+29):
        if g(x,3,z).startswith(("smooth_quartz_stairs","smooth_quartz_slab")) and g(x,4,z) in(QZ,PI,CH): s(x,3,z,QZ)
print("formes accordées :",lisser())
for p in [p for p,b in G.items() if b==AIR]: del G[p]
# ============ quatre mosaïques sous la coupole : les bannières de l'Empire, sur les pendentifs
R_,O_,B_r="red_wool","orange_concrete","brown_concrete"
def briques(u,v):                                    # Skyrønk : « bannière orange aux briques de gueule »
    if v%2==0: return O_
    return O_ if (u+(2 if v%4==1 else 0))%4==0 else R_
def bague(u,v,r1,r2): return r1<=hyp(u,v)<r2
def motif(qui,u,v):
    U,V=round(u),round(v); d=hyp(u,v); t=(math.degrees(math.atan2(u,v))-18)%36; t=min(t,36-t)
    roue_=lambda: B_r if d<.95 or 2.3<=d<3.9 or (3.9<=d<5.3 and t<8.5) else None
    if qui=="skyronk": return briques(U,V)
    if qui=="federal": return B_r if d<.95 or 1.8<=d<3.1 or (3.1<=d<4.3 and t<10) else O_ if d<1.8 else briques(U,V)
    if qui=="colonial":                              # sceau de Wozorikr : roue de cuivre à rayons
        if d<5.4: return B_r if 4.1<=d or d<1.2 or abs(u)<.8 or abs(v)<.8 else "waxed_cut_copper"
        return "yellow_terracotta"
    if d<5.6: return roue_() or O_                   # consulaire : disque orange, engrenage, deux bandes
    return R_
QUI={(1,-1):"skyronk",(1,1):"consulaire",(-1,-1):"federal",(-1,1):"colonial"}   # (est/ouest, nord/sud)
MOS=set()
for x in range(36,64):
    for z in range(12,40):
        for y in range(29,41):
            X,Z=x-49.5,z-25.5; h=hyp(X,Z); R=math.sqrt(h*h+(y-YC)**2)
            if not(abs(X)<13 and abs(Z)<13 and h>=12.2 and 17.6<=R<18.75 and "sandstone" in g(x,y,z)): continue
            ph=math.atan2(abs(Z),abs(X))-math.pi/4; u=h*ph*(1 if X*Z>0 else -1)
            s(x,y,z,motif(QUI[(1 if X>0 else -1,1 if Z>0 else -1)],u,y-37.9)); MOS.add((x,y,z))
print("mosaïques :",len(MOS),"blocs")
# ============ sol autour du bâtiment : un trottoir, puis l'herbe (sinon le collage creuse une tranchée)
bx=[p[0] for p in G]; bz=[p[2] for p in G]; PIED={(p[0],p[2]) for p in G if p[1]==0}
for x in range(min(bx),max(bx)+1):
    for z in range(min(bz),max(bz)+1):
        if (x,z) in PIED: continue
        pres=any((x+a,z+c) in PIED for a in(-2,-1,0,1,2) for c in(-2,-1,0,1,2)); bord=any((x+a,z+c) in PIED for a in(-1,0,1) for c in(-1,0,1))
        s(x,0,z,("polished_andesite" if bord else LI) if pres or x<-28 else "grass_block[snowy=false]")
# ============ pierre grise dehors, pierre claire dedans : on remplit d'air les deux côtés et on regarde quelles faces ils touchent
from collections import deque
PORTES={(x,y,z) for x in(-19,-18) for y in range(1,9) for z in range(17,35)}|{(x,y,z) for x in(112,113,114) for y in range(1,8) for z in range(18,34)}|{(x,y,z) for x in range(1,12) for y in range(1,9) for z in(52,53)}
V6=((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))
def air(dep):
    v={dep}; q=deque([dep])
    while q:
        p=q.popleft()
        for d in V6:
            n=(p[0]+d[0],p[1]+d[1],p[2]+d[2])
            if n in v or n in G or n in PORTES or not(-36<=n[0]<=118 and 0<=n[1]<=98 and -14<=n[2]<=65): continue
            v.add(n); q.append(n)
    return v
DEDANS=air((50,2,25)); DEHORS=air((-36,1,-14)); assert not DEDANS&DEHORS
GRIS={QZ:"polished_diorite",QB:"stone_bricks",CS:"polished_andesite",SA:"stone_bricks",CH:"chiseled_stone_bricks",PI:"polished_diorite","diorite_wall":"andesite_wall","sandstone_wall":"stone_brick_wall",
  "smooth_quartz_stairs":"polished_diorite_stairs","smooth_quartz_slab":"polished_diorite_slab","smooth_sandstone_stairs":"stone_brick_stairs","smooth_sandstone_slab":"stone_brick_slab"}
nb=0
for p,b in list(G.items()):
    if p[1]==0: continue
    t=[(p[0]+a,p[1]+c,p[2]+e) for a in(-1,0,1) for c in(-1,0,1) for e in(-1,0,1) if abs(a)+abs(c)+abs(e) in(1,2)]
    f=t if False else [(p[0]+d[0],p[1]+d[1],p[2]+d[2]) for d in V6]
    ext=any(q in DEHORS for q in t+f); inte=any(q in DEDANS for q in f)
    if ext and (not inte or p[0]<=-18):
        n=b.split("[")[0]; c=GRIS.get(b) or (b.replace(n,GRIS[n]) if n in GRIS else None)
        if c: G[p]=c; nb+=1
print("pierres grises :",nb)
# ============ textures : aucun grand aplat d'un seul bloc. Bruit en taches (3 à 5 blocs) + grain fin, plus brut en bas des murs
import random
rnd=random.Random(28052018); RES={}
def bruit(x,y,z,e,g0):
    """Bruit lisse : valeurs tirées aux nœuds d'une grille de pas e, interpolées."""
    def v(i,j,l):
        k=(g0,i,j,l)
        if k not in RES: RES[k]=rnd.random()
        return RES[k]
    X,Y,Z=x/e,y/e,z/e; i,j,l=math.floor(X),math.floor(Y),math.floor(Z); lis=lambda t:t*t*(3-2*t); a,b,c=lis(X-i),lis(Y-j),lis(Z-l)
    return sum(v(i+p,j+q,l+r)*(a if p else 1-a)*(b if q else 1-b)*(c if r else 1-c) for p in(0,1) for q in(0,1) for r in(0,1))
def aplat(p,b):
    """Le bloc est-il au milieu d'une surface unie ? (les colonnes et moulures, fines, restent nettes)"""
    x,y,z=p
    for plan in(((1,0,0),(0,1,0)),((0,0,1),(0,1,0)),((1,0,0),(0,0,1))):
        u,w=plan; n=sum(g(x+i*u[0]+j*w[0],y+i*u[1]+j*w[1],z+i*u[2]+j*w[2])==b for i in(-1,0,1) for j in(-1,0,1) if (i,j)!=(0,0))
        if n>=6: return True
    return False
# recettes : du plus sombre ou plus brut au plus clair, avec leurs proportions
MUR=[("cobblestone",9),("cracked_stone_bricks",6),("stone_bricks",38),("stone",15),("andesite",16),("polished_andesite",13)]
CLAIR=[("polished_andesite",5),("diorite",15),("polished_diorite",66),("calcite",14)]
RECETTES={"stone_bricks":(MUR,.35),"polished_diorite":(CLAIR,.25),"polished_andesite":([("stone",18),("andesite",24),("polished_andesite",58)],.1),
  QZ:([("calcite",16),(QB,20),("quartz_block",20),(QZ,40)],.12),QB:([("calcite",20),(QZ,17),("quartz_block",14),(QB,44)],.2),
  SA:([("sandstone",24),(CS,22),(SA,54)],0),CS:([("sandstone",20),(SA,20),(CS,60)],0),
  TU:([("cracked_deepslate_tiles",16),("deepslate_bricks",20),(TU,52),("cobbled_deepslate",12)],0),FE:([("deepslate_bricks",12),("deepslate_tiles",14),(FE,74)],0)}
SOL={"polished_andesite":([("stone",12),("andesite",22),("polished_andesite",66)],0),LI:([("polished_andesite",7),("stone",10),(LI,83)],0),FE:([("deepslate_tiles",20),(FE,80)],0),QZ:([("calcite",12),("quartz_block",18),(QZ,70)],0),
  "orange_terracotta":([("terracotta",14),("orange_terracotta",86)],0),BRQ:([("brown_terracotta",100)],0)}
ECRAN={(100,y,z) for y in range(1,21) for z in range(13,39)}        # le mur de scène reste uni : il recevra un écran
def melanger(R,garde):
    lots={}
    for p,b in G.items():
        if b in R and garde(p,b): lots.setdefault(b,[]).append(p)
    neuf={}
    for b,ps in lots.items():
        rec,pente=R[b]; note={p:.62*bruit(*p,4,b)+.38*rnd.random()+pente*min(1,p[1]/24) for p in ps}
        tot=sum(q for _,q in rec); ps.sort(key=lambda p:note[p]); n=len(ps); i=0; cum=0
        for nom,q in rec:
            cum+=q; fin=round(n*cum/tot)
            for p in ps[i:fin]: neuf[p]=nom
            i=fin
    return neuf
A_=melanger(RECETTES,lambda p,b:p[1]>0 and p not in ECRAN and aplat(p,b)); B_=melanger(SOL,lambda p,b:p[1] in(0,10) and (p[1]==0 or b in(LI,)))
G.update(A_); G.update(B_)
# patine du cuivre et usure légère des moulures, sans changer la forme
pat=[p for p,b in G.items() if b.startswith("waxed_oxidized_cut_copper")]; nt={p:.7*bruit(*p,4,"cu")+.3*rnd.random() for p in pat}; seuil=sorted(nt.values())[int(len(pat)*.24)]
for p in pat:
    if nt[p]<seuil: G[p]=G[p].replace("waxed_oxidized","waxed_weathered")
for p,b in list(G.items()):
    n=b.split("[")[0]; u=rnd.random()
    if n in("polished_diorite_stairs","polished_diorite_slab") and u<.12: G[p]=b.replace("polished_diorite","diorite")
    elif n in("stone_brick_stairs","stone_brick_slab") and u<.3: G[p]=b.replace("stone_brick","andesite" if u<.18 else "cobblestone")
    elif n in("deepslate_tile_slab",) and u<.2: G[p]=b.replace("deepslate_tile","deepslate_brick")
print("blocs texturés :",len(A_)+len(B_))
print("raccords :",raccords())
xs,ys,zs=zip(*G); print("emprise x",min(xs),max(xs),"y",min(ys),max(ys),"z",min(zs),max(zs))
sauver("hall-evenements-v7.schem","Hall des evenements v7, vide",(min(xs)-5,1,25))
json.dump({f"{x},{y},{z}":b for (x,y,z),b in G.items()},open("blocs.json","w"))
C=Counter(b.split("[")[0] for b in G.values()); print("or",C[OR],"| escaliers",sum(v for k,v in C.items() if k.endswith("_stairs")),"dalles",sum(v for k,v in C.items() if k.endswith("_slab")),"vitres",sum(v for k,v in C.items() if k.endswith("_pane")),"verre",C["glass"],"murets",sum(v for k,v in C.items() if k.endswith("_wall")),"barreaux",C[BAR])
print(sorted(C))
