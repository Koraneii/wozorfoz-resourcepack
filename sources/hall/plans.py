"""Planche : plan au sol, façade, coupe, tirés des blocs eux-mêmes. 1 bloc = S px."""
import json,re
from PIL import Image,ImageDraw,ImageFont
F={tuple(map(int,k.split(','))):b for k,b in json.load(open('blocs.json')).items()}
C=dict(re.findall(r'(\w+):"(#[0-9a-f]{6})"',open('modele.html').read().split('COUL={')[1].split('}')[0]))
def col(b):
    n=b.split('[')[0]
    for q in('_slab','_stairs','_wall'): n=n.replace(q,'') if q!='_wall' or n.endswith('_wall') else n
    return tuple(int(C[n][i:i+2],16) for i in(1,3,5))
omb=lambda c,k:tuple(int(v*k) for v in c)
S=16; ENC=(43,31,25); ROU=(195,32,24); FOND=(247,240,226); GRI=(120,100,84)
R='/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'; f=lambda t,b='':ImageFont.truetype(R%b,t); TI=ImageFont.truetype('../choreo/hymne/PlayfairDisplay_800ExtraBold.ttf',84); T2=ImageFont.truetype('../choreo/hymne/PlayfairDisplay_800ExtraBold.ttf',46)

C.setdefault("iron_bars","#8a8d88")
P=Image.new('RGB',(2560,3560),FOND); d=ImageDraw.Draw(P)
d.text((100,48),"Hall des événements, version 5",font=TI,fill=ENC); d.text((102,160),"Bâtiment vide. 1 carreau = 1 bloc. Cotes en blocs.",font=f(28),fill=GRI)
def carre(x,y,c,s=S): d.rectangle([x,y,x+s-1,y+s-1],fill=c); d.line([x,y+s-1,x+s-1,y+s-1],fill=omb(c,.93)); d.line([x+s-1,y,x+s-1,y+s-1],fill=omb(c,.93))
def cote(x0,y0,x1,y1,t):
    d.line([x0,y0,x1,y1],fill=ROU,width=3); h=y0==y1
    for x,y in((x0,y0),(x1,y1)): d.line([x,y-9,x,y+9] if h else [x-9,y,x+9,y],fill=ROU,width=3)
    F_=f(25,'-Bold'); w=d.textlength(t,font=F_); mx,my=(x0+x1)/2,(y0+y1)/2; d.rectangle([mx-w/2-7,my-16,mx+w/2+7,my+16],fill=FOND); d.text((mx,my),t,font=F_,fill=ROU,anchor='mm')
X=lambda x:110+(x+30)*S; Z=lambda z:350+(z+11)*S
d.text((100,225),"Rez-de-chaussée",font=T2,fill=ENC)
for x in range(-30,116):
    for z in range(-11,63):
        m=F.get((x,2,z)) or F.get((x,1,z)); g=F.get((x,0,z))
        if m: carre(X(x),Z(z),(52,42,38) if 'glass' not in m and 'bars' not in m else (150,200,215))
        elif g: c=col(g); carre(X(x),Z(z),tuple(int(v*.4+240*.6) for v in c))
def nom(x,z,t,s=28,sub=None):
    ft=f(s,'-Bold'); w=d.textlength(t,font=ft); w2=d.textlength(sub,font=f(23)) if sub else 0; W=max(w,w2)/2+14; h=24 if not sub else 38
    d.rounded_rectangle([X(x)-W,Z(z)-h,X(x)+W,Z(z)+h],8,fill=FOND); d.text((X(x),Z(z)-(13 if sub else 0)),t,font=ft,fill=ENC,anchor='mm')
    if sub: d.text((X(x),Z(z)+18),sub,font=f(23),fill=GRI,anchor='mm')
nom(18,26,"Nef",38,"24 × 100, 42 de haut"); nom(50,26,"Coupole",30,"77 de haut"); nom(82,26,"Nef",34); nom(30,6,"Bas-côté nord",28,"12 × 100, 8 de haut"); nom(74,46,"Bas-côté sud",28,"12 × 100, 8 de haut")
nom(-9.5,26,"Vestibule",24,"25 de haut"); nom(-9,9.5,"Aile",24); nom(-9,42.5,"Aile",24); nom(107,26,"Fond",26); nom(-9.5,.9,"Escalier des tribunes",22); nom(-9.5,51.1,"Escalier des tribunes",22)
def fl(pts):
    q=[(X(a),Z(b)) for a,b in pts]; d.line(q,fill=ROU,width=7); (a,b),(e,g)=q[-2:]; n=max(1,((e-a)**2+(g-b)**2)**.5); u,v=(e-a)/n,(g-b)/n; d.polygon([(e+u*24,g+v*24),(e-v*15,g+u*15),(e+v*15,g-u*15)],fill=ROU)
fl([(-6,21),(-6,13)]); fl([(-5,7),(14,7)]); fl([(60,6),(98,6)]); fl([(107,9),(107,19)]); fl([(107,33),(107,42)]); fl([(98,46),(88,46)]); fl([(60,46),(12,46)]); fl([(5.9,47),(5.9,57)])
d.text((X(10),Z(59)),"sortie vers la scène, 6 de large",font=f(26,'-Bold'),fill=ROU,anchor='lm'); d.text((X(48),Z(59)),"Trait rouge : parcours de l'expo, à plat, sans repasser par la nef",font=f(24),fill=GRI,anchor='lm')
cote(X(-30),Z(-11)-34,X(116),Z(-11)-34,"146, hors drapeaux"); cote(X(116)+30,Z(-4),X(116)+30,Z(56),"60")
def vue(ox,sol,titre,choix,z0,z1):
    d.text((ox,sol-98*S-70),titre,font=T2,fill=ENC)
    for z in range(z0,z1+1):
        for y in range(0,97):
            c=choix(y,z)
            if c: carre(ox+(z+11)*S,sol-(y+1)*S,c)
    d.line([ox-10,sol,ox+75*S,sol],fill=ENC,width=4)
def face(y,z):
    for x in range(-33,116):
        b=F.get((x,y,z))
        if b: c=col(b); return omb(c,1 if x<=-24 else .9 if x<=-17 else .8 if x<=0 else .7)
def coupe(y,z):
    if F.get((49,y,z)) and not any(q in F[(49,y,z)] for q in('bars','pane')): return (52,42,38)
    for x in range(50,103):
        b=F.get((x,y,z))
        if b: c=col(b); return tuple(int(v*.6+230*.4) for v in c)
sol=3330; a,b=100,1330
vue(a,sol,"Façade d'entrée",face,-11,62); vue(b,sol,"Coupe sur la coupole",coupe,-11,62)
cote(a+S,sol+38,a+73*S,sol+38,"72"); cote(a+76*S,sol-S,a+76*S,sol-96*S,"95")
cote(b+(14+11)*S,sol+38,b+(38+11)*S,sol+38,"nef 24"); cote(b+11*S,sol+38,b+(12+11)*S,sol+38,"12"); cote(b+(40+11)*S,sol+38,b+(52+11)*S,sol+38,"12")
cote(b+30*S,sol-S,b+30*S,sol-78*S,"77")
d.text((100,3440),"Écran de scène : mur plat au fond de la nef, 18 × 19 au centre, ou 24 × 13 au-dessus des portes. Tribunes ouvertes sur la nef, à 10 de haut, reliées par une passerelle.",font=f(27),fill=ENC)
d.text((100,3482),"Aucune source de lumière fixe. Poteaux de la nef : 1 bloc de large, tous les 12 blocs.",font=f(27),fill=ENC)
P.save("plan-hall-v5.png")
