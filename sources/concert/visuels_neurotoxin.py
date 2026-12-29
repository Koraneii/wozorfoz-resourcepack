"""Visuels animés des écrans pour « Neurotoxin » (174 BPM). Dessins originaux : neurones, poison, œil dans la goutte.
Aplats francs et formes qui reviennent (WzEcrans 1.4 ne redessine que les tuiles nouvelles).
Les fonds pleins ne changent que tous les 2 temps (1,45 fois par seconde) : pas de clignotement rapide plein écran."""
import math, os, random
from PIL import Image, ImageDraw, ImageFont
BEAT=60/174/0.05; OUT="ecrans_neuro"; os.makedirs(OUT,exist_ok=True)
F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; C,S=(480,288),(256,544)
NOIR=(6,10,8); FOND=(8,30,18); ACIDE=(150,255,60); ACIDE_F=(30,90,24); ROUGE=(235,30,50); ROUGE_F=(90,8,22); BLANC=(244,250,240); VIOLET=(120,50,220); VIOLET_F=(36,14,70)
def texte(d,xy,s,t,c): d.text(xy,s,font=ImageFont.truetype(F,t),fill=c,anchor="mm")
def durees(n,temps):
    b=[round(i*temps*BEAT) for i in range(n+1)]; return [b[i+1]-b[i] for i in range(n)]
def neuf(t,f=NOIR): im=Image.new("RGB",t,f); return im,ImageDraw.Draw(im)
def sauver(nom,ims,tk=None):
    big=[i.resize((i.width*4,i.height*4),Image.NEAREST).convert("P",palette=Image.ADAPTIVE,colors=32) for i in ims]
    if tk: p=f"{OUT}/{nom}.gif"; big[0].save(p,save_all=True,append_images=big[1:],duration=[t*50 for t in tk],loop=0,disposal=1,optimize=False)
    else: p=f"{OUT}/{nom}.png"; big[0].save(p)
def hexa(d,x,y,r,c,ep=0):
    p=[(x+r*math.cos(math.pi*(i/3+1/6)),y+r*math.sin(math.pi*(i/3+1/6))) for i in range(6)]
    d.polygon(p,fill=c) if not ep else d.line(p+p[:2],fill=c,width=ep,joint="curve")
def goutte(d,x,y,r,c,oeil=None,ouvert=1,pupille=None):
    """Goutte de poison ; dedans, un œil fendu."""
    p=[]
    for i in range(61):
        a=math.pi*(-.18+1.36*i/60); p.append((x+r*math.cos(a),y+r*.25+r*math.sin(a)))
    d.polygon(p+[(x,y-r*1.45)],fill=c)
    if oeil:
        l,h=r*.68,r*.42*ouvert; cy=y+r*.25
        if ouvert<.1: d.line([(x-l,cy),(x+l,cy)],fill=oeil,width=5); return
        d.polygon([(x-l,cy),(x-l*.4,cy-h),(x+l*.4,cy-h),(x+l,cy),(x+l*.4,cy+h),(x-l*.4,cy+h)],fill=oeil)
        d.polygon([(x,cy-h*.95),(x+r*.11,cy),(x,cy+h*.95),(x-r*.11,cy)],fill=pupille or c)
R=random.Random(7)
def reseau(t,n,mini):
    pts=[]
    while len(pts)<n:
        q=(R.randrange(34,t[0]-34),R.randrange(34,t[1]-34))
        if all(math.dist(q,o)>mini for o in pts): pts.append(q)
    pts.sort(key=lambda q:q[0]+q[1] if t[0]>t[1] else -q[1]); lien=[]
    for i,q in enumerate(pts):
        for j in sorted(range(i),key=lambda j:math.dist(q,pts[j]))[:2]: lien.append((j,i))
    return pts,lien
NC,NS=reseau(C,14,68),reseau(S,14,68)
def neurones(d,res,k,n,c_on,c_off,tout=False):
    """L'influx parcourt le réseau : k = avancée sur n."""
    pts,lien=res; front=(k%n)/n*(len(pts)+3)
    on=lambda i: tout and i<=front or abs(i-front)<2.2
    for a,b in lien: d.line([pts[a],pts[b]],fill=c_on if on(a) and on(b) else c_off,width=5)
    for i,(x,y) in enumerate(pts):
        r=15 if on(i) else 10
        for q in range(5): a=q*math.tau/5+i; d.line([(x,y),(x+r*1.8*math.cos(a),y+r*1.8*math.sin(a))],fill=c_on if on(i) else c_off,width=4)
        d.ellipse([x-r,y-r,x+r,y+r],fill=c_on if on(i) else c_off)
def bulles(d,t,k,n,c,nb,g=11):
    for j in range(nb):
        x=(j*97+40)%(t[0]-30)+15; y=t[1]+20-((j*83+k*(t[1]+40)/n)%(t[1]+40)); r=6+(j%4)*4; d.ellipse([x-r,y-r,x+r,y+r],outline=c,width=3)

def intro():
    a,b=[],[]
    for k in range(10):
        im,d=neuf(C); neurones(d,NC,k,9.99,ACIDE_F if k<5 else ACIDE,(16,34,22),True)
        if k>=6: d.rectangle([20,104,460,184],fill=NOIR); texte(d,(240,146),"NEUROTOXIN",60,ACIDE if k%2==0 else BLANC)
        a.append(im); im,d=neuf(S); neurones(d,NS,k,9.99,ACIDE_F if k<5 else ACIDE,(16,34,22),True); b.append(im)
    sauver("neuro-intro-c",a,durees(10,2)); sauver("neuro-intro-s",b,durees(10,2))
def drop():
    a,b=[],[]
    for k in range(8):
        t=k//2; h=k%2; f,l=((ACIDE,NOIR),(NOIR,ACIDE),(ROUGE,NOIR),(NOIR,ROUGE))[t]
        im,d=neuf(C,f)
        for i in range(5):                                  # chaîne de molécules
            x=48+i*96; y=144+(26 if i%2 else -26); 
            if i<4: d.line([(x,y),(x+96,144+(26 if (i+1)%2 else -26))],fill=l,width=9)
            hexa(d,x,y,52 if (i+t)%2==0 and h==0 else 42,l)
            hexa(d,x,y,20 if h==0 else 14,f)
        d.rectangle([0,0,480,14],fill=l); d.rectangle([0,274,480,288],fill=l); a.append(im)
        im,d=neuf(S,f)
        for j in range(5):
            y=60+j*106; hexa(d,128,y,58 if (j+k)%2==0 else 46,l); hexa(d,128,y,24,f)
        b.append(im)
    sauver("neuro-drop-c",a,durees(8,1)); sauver("neuro-drop-s",b,durees(8,1))
def couplet():
    a,b=[],[]
    for k in range(16):
        im,d=neuf(C,NOIR); neurones(d,NC,k,16,VIOLET if k%8<4 else ACIDE,VIOLET_F); a.append(im)
        im,d=neuf(S,NOIR); neurones(d,NS,k,16,VIOLET if k%8<4 else ACIDE,VIOLET_F); b.append(im)
    sauver("neuro-couplet-c",a,durees(16,1)); sauver("neuro-couplet-s",b,durees(16,1))
def montee():
    """6 mesures : le poison monte, puis passe au rouge."""
    a,b=[],[]
    for k in range(12):
        c,cf=(ACIDE,ACIDE_F) if k<8 else (ROUGE,ROUGE_F)
        im,d=neuf(C); hb=250-k*19
        for i in range(3):                                  # trois fioles
            x=90+i*150; niv=hb+(8 if (i+k)%2 else 0)
            d.rectangle([x-44,40,x+44,262],fill=(20,34,26)); d.rectangle([x-44,max(52,niv),x+44,262],fill=c)
            d.rectangle([x-56,26,x+56,42],fill=BLANC); d.line([(x-46,42),(x-46,264),(x+46,264),(x+46,42)],fill=BLANC,width=5)
            for j in range(3):
                y=250-((j*61+k*37)%200)
                if y>niv+10: d.ellipse([x-24+j*20,y-7,x-10+j*20,y+7],fill=cf)
        a.append(im)
        im,d=neuf(S); y=544-(k+1)*44; d.rectangle([0,max(0,y),256,544],fill=c)
        for i in range(4): d.polygon([(i*64,y+1),(i*64+32,y-22),(i*64+64,y+1)],fill=c)
        for j in range(8):
            q=530-((j*71+k*44)%520)
            if q>y+16: d.ellipse([20+j*28,q-9,38+j*28,q+9],fill=cf)
        b.append(im)
    sauver("neuro-montee-c",a,durees(12,2)); sauver("neuro-montee-s",b,durees(12,2))
def coupure():
    """2 mesures presque vides : le pouls ralentit, puis l'œil s'ouvre."""
    a,b=[],[]
    for k in range(8):
        im,d=neuf(C)
        if k<4:
            x=60+k*110; p=[(0,144)]
            if k<3: p+=[(x-30,144),(x-14,70+k*16),(x+6,214-k*14),(x+22,144)]
            d.line(p+[(480,144)],fill=ROUGE,width=6,joint="curve")
        else: goutte(d,240,140,92,ROUGE_F if k<6 else ROUGE,BLANC if k>5 else (130,120,122),(0,.35,.7,1)[k-4],NOIR)
        a.append(im)
    sauver("neuro-coupure-c",a,durees(8,1)); im,d=neuf(S); d.line([(128,0),(128,544)],fill=ROUGE_F,width=6); sauver("neuro-coupure-s",[im])
def refrain(nom,sous):
    a,b=[],[]
    for k in range(16):
        t=(k//2)%8; h=k%2; f,l,e=((ACIDE,NOIR,ACIDE),(NOIR,ACIDE,NOIR),(VIOLET,BLANC,VIOLET),(NOIR,VIOLET,BLANC),(ACIDE,NOIR,ACIDE),(NOIR,ACIDE,NOIR),(ROUGE,BLANC,ROUGE),(NOIR,ROUGE,BLANC))[t]
        im,d=neuf(C,f)
        for s in(-1,1):                                     # épines qui jaillissent
            for j in range(4):
                y=36+j*72; L=(118 if h==0 else 84)-abs(j-1.5)*12; x0=240+s*240
                d.polygon([(x0,y-26),(x0-s*L,y),(x0,y+26)],fill=l)
        goutte(d,240,146-(20 if sous else 0),(84 if h==0 else 74)-(8 if sous else 0),l,f,1 if k%8!=7 else 0,l)
        if sous: d.rectangle([150,240,330,288],fill=f); texte(d,(240,264),sous,36,l)
        a.append(im)
        im,d=neuf(S,f)
        if t%2==0: goutte(d,128,280,(92 if h==0 else 82),l,f,1,l)
        else:
            for j in range(3): goutte(d,128,100+j*170+(14 if h else 0),40,l)
        b.append(im)
    sauver(nom+"-c",a,durees(16,1)); sauver(nom+"-s",b,durees(16,1))
def lourd():
    a,b=[],[]
    for k in range(8):
        im,d=neuf(C,NOIR)
        for i in range(9):                                  # bandes décalées, comme un signal cassé
            y=i*32; x=((i*7+k*5)%6)*32; w=((i*5+k*3)%4+2)*48
            d.rectangle([x,y+3,x+w,y+28],fill=ROUGE if (i+k)%3 else BLANC); d.rectangle([480-x-w//2,y+3,480-x,y+28],fill=ROUGE_F)
        if k%4<2: goutte(d,240,146,84,NOIR); goutte(d,240,146,72,ROUGE,BLANC,1,NOIR)
        a.append(im)
        im,d=neuf(S,NOIR)
        for i in range(17):
            w=((i*5+k*3)%5+1)*24; d.rectangle([128-w,i*32+3,128+w,i*32+28],fill=ROUGE if (i+k)%3 else ROUGE_F)
        b.append(im)
    sauver("neuro-lourd-c",a,durees(8,2)); sauver("neuro-lourd-s",b,durees(8,2))
def pont():
    a,b=[],[]
    for k in range(16):
        im,d=neuf(C,FOND); bulles(d,C,k,16,ACIDE_F,16); goutte(d,240,146,60,ACIDE,NOIR,(1,.8,.5,.25,0,0,0,0,0,0,0,0,.25,.5,.8,1)[k],ACIDE); a.append(im)
        im,d=neuf(S,FOND); bulles(d,S,k,16,ACIDE if k%16<16 else 0,14); b.append(im)
    sauver("neuro-pont-c",a,durees(16,2)); sauver("neuro-pont-s",b,durees(16,2))
def fin():
    im,d=neuf(C); goutte(d,240,112,56,ACIDE,NOIR,0); texte(d,(240,222),"WÔZORFÔZ",44,BLANC); texte(d,(240,262),"9 ANS",24,ACIDE); sauver("neuro-fin-c",[im])
    im,d=neuf(S); goutte(d,128,270,66,ACIDE_F); sauver("neuro-fin-s",[im])
intro();drop();couplet();montee();coupure();refrain("neuro-refrain",None);refrain("neuro-final","9 ANS");lourd();pont();fin()
# planche de contrôle
import glob
L=[]
for f in sorted(glob.glob(OUT+"/*")):
    im=Image.open(f); n=getattr(im,"n_frames",1); v=[]
    for i in range(6): im.seek(min(n-1,i*n//6)); v.append(im.convert("RGB").resize((160,96) if im.width>im.height else (45,96)))
    r=Image.new("RGB",(170*6 if "-c." in f else 50*6,100),(90,90,90)); 
    for i,q in enumerate(v): r.paste(q,(i*(170 if "-c." in f else 50),2))
    L.append((f,r))
P=Image.new("RGB",(1340,1010),(90,90,90))
for i,(f,r) in enumerate(L): P.paste(r,(0 if "-c." in f else 1030,(i//2)*101))
P.save("planche.png"); print([os.path.basename(f) for f,_ in L])
