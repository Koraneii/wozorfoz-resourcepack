"""Visuels animés des écrans pour « DEMON'S SHOT » (126 BPM), calés sur les temps.
Mêmes règles que visuels_evil.py : dessin au quart, aplats francs, durées en ticks. Dessins originaux."""
import math, os
from PIL import Image, ImageDraw, ImageFont
BEAT = 60 / 126 / 0.05
OUT = "ecrans_demon"; os.makedirs(OUT, exist_ok=True)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
C, S = (480, 288), (256, 544)
NOIR=(10,6,14); NUIT=(28,8,40); ROSE=(255,60,150); ROSE_F=(110,14,70); CYAN=(40,225,235); CYAN_F=(8,60,80)
BLANC=(248,244,250); VIOLET=(130,50,230); VERT=(120,245,90); VERT_F=(20,70,20)
police=lambda t: ImageFont.truetype(F,t)
def texte(d,xy,s,t,c): d.text(xy,s,font=police(t),fill=c,anchor="mm")
def durees(nb,par):
    b=[round(i*BEAT/par) for i in range(nb*par+1)]; return [max(1,b[i+1]-b[i]) for i in range(nb*par)]
def neuf(t,f=NOIR):
    im=Image.new("RGB",t,f); return im,ImageDraw.Draw(im)
def sauver(nom,ims,tk=None):
    big=[i.resize((i.width*4,i.height*4),Image.NEAREST).convert("P",palette=Image.ADAPTIVE,colors=32) for i in ims]
    if tk: p=f"{OUT}/{nom}.gif"; big[0].save(p,save_all=True,append_images=big[1:],duration=[t*50 for t in tk],loop=0,disposal=1,optimize=False)
    else: p=f"{OUT}/{nom}.png"; big[0].save(p)
    print(nom,len(big),os.path.getsize(p)//1024,"Ko")
def coeur(d,cx,cy,r,c,cornes=None,yeux=None):
    """Cœur à cornes, avec deux yeux fendus."""
    k=cornes or c
    for s in (-1,1):
        d.polygon([(cx+s*r*.30,cy-r*.72),(cx+s*r*.80,cy-r*.62),(cx+s*r*1.02,cy-r*1.35),(cx+s*r*.62,cy-r*1.08)],fill=k)
    pts=[]
    for i in range(72):
        a=2*math.pi*i/72; x=16*math.sin(a)**3; y=13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a)
        pts.append((cx+x/16*r,cy-y/16*r-r*.05))
    d.polygon(pts,fill=c)
    if yeux:
        for s in (-1,1): d.polygon([(cx+s*r*.16,cy-r*.05),(cx+s*r*.62,cy-r*.38),(cx+s*r*.52,cy+r*.06)],fill=yeux)
def oeil(d,cx,cy,l,h,s,ouvert,iris):
    """Œil en amande ; ouvert de 0 à 1."""
    if ouvert<.08: d.line([(cx-l,cy+s*h*.25),(cx+l,cy-s*h*.25)],fill=iris,width=5); return
    o=h*ouvert
    d.polygon([(cx-l,cy+s*h*.3),(cx-l*.3,cy-o),(cx+l*.5,cy-o*.9),(cx+l,cy-s*h*.3),(cx+l*.3,cy+o*.8),(cx-l*.5,cy+o*.7)],fill=iris)
    d.ellipse([cx-l*.10,cy-o*.8,cx+l*.10,cy+o*.7],fill=NOIR)

def intro():
    a,b=[],[]
    for k in range(16):
        im,d=neuf(C); v=min(1,(k%16)/10)
        for s in (-1,1): oeil(d,C[0]//2+s*105,120,78,44,s,v if k not in (13,) else 0,ROSE)
        if k>=8: texte(d,(C[0]//2,235),"DEMON'S SHOT",36,BLANC if k%2==0 else ROSE)
        a.append(im)
        im,d=neuf(S)
        for j in range(9):
            y=S[1]-30-j*58
            if j<=k//2+1: d.rectangle([S[0]//2-60+j*4,y-34,S[0]//2+60-j*4,y],fill=ROSE_F if j<k//2+1 else ROSE)
        b.append(im)
    sauver("demon-intro-c",a,durees(16,1)); sauver("demon-intro-s",b,durees(16,1))

def couplet():
    a,b=[],[]
    for k in range(16):
        t,h=divmod(k,2); im,d=neuf(C)
        c1,c2=(ROSE,CYAN) if t%2==0 else (CYAN,ROSE)
        for i in range(5):                         # cinq cœurs qui sautent chacun leur tour
            up=(i+t)%2==0 and h==0
            coeur(d,48+i*96,170-(34 if up else 0),40 if up else 34,c1 if i%2==0 else c2,yeux=NOIR)
        d.rectangle([0,232,C[0],240],fill=c1 if h==0 else NUIT)
        texte(d,(C[0]//2,264),"WÔZORFÔZ",26,BLANC); a.append(im)
        im,d=neuf(S)
        for j in range(-1,8):                      # damier de losanges qui monte
            y=j*84-(t%2)*42-(h*14)
            for i in range(2):
                x=70+i*116; c=c1 if (i+j)%2==0 else c2
                d.polygon([(x,y),(x+48,y+42),(x,y+84),(x-48,y+42)],fill=c if h==0 else tuple(q//2 for q in c))
        b.append(im)
    sauver("demon-couplet-c",a,durees(8,2)); sauver("demon-couplet-s",b,durees(8,2))

def pre():
    a,b=[],[]
    for k in range(16):
        im,d=neuf(C,NUIT)
        for j in range(7):                          # ondes concentriques lentes
            r=((j*52+k*22.75)%364)
            if r>8: d.ellipse([240-r*1.3,144-r*.8,240+r*1.3,144+r*.8],outline=VIOLET if j%2 else CYAN,width=5)
        coeur(d,240,150,46+(8 if k%4 in(2,3) else 0),ROSE,yeux=NUIT); a.append(im)
        im,d=neuf(S,NUIT)
        for j in range(6):
            r=(j*60+k*22.5)%360
            if r>8: d.ellipse([128-r*.6,272-r,128+r*.6,272+r],outline=VIOLET if j%2 else CYAN,width=5)
        b.append(im)
    sauver("demon-pre-c",a,durees(8,2)); sauver("demon-pre-s",b,durees(8,2))

def montee():
    a,b=[],[]
    for k in range(8):                              # 2 mesures : le cœur grossit jusqu'à déborder
        im,d=neuf(C,NOIR if k<6 else ROSE_F); coeur(d,240,160,30+k*17,ROSE if k%2==0 else BLANC,yeux=NOIR); a.append(im)
        im,d=neuf(S,NOIR if k<6 else ROSE_F)
        for j in range(8):
            if j<=k: d.polygon([(28,520-j*64),(128,470-j*64),(228,520-j*64),(228,494-j*64),(128,444-j*64),(28,494-j*64)],fill=ROSE if (j+k)%2 else BLANC)
        b.append(im)
    sauver("demon-montee-c",a,durees(8,1)); sauver("demon-montee-s",b,durees(8,1))

def regard():
    """La mesure de silence avant chaque refrain : deux yeux s'ouvrent dans le noir."""
    a=[]
    for o in (0,.25,.7,1):
        im,d=neuf(C)
        for s in (-1,1): oeil(d,240+s*115,144,95,62,s,o,ROSE)
        a.append(im)
    sauver("demon-regard-c",a,durees(4,1)); im,d=neuf(S); sauver("demon-regard-s",[im])

def refrain(nom,sous):
    a,b=[],[]
    for k in range(16):
        t,h=divmod(k,2); f,l=((ROSE,BLANC),(CYAN,NOIR),(ROSE,BLANC),(VIOLET,CYAN))[t%4]
        if h: f,l=NOIR,(ROSE if t%2==0 else CYAN)
        im,d=neuf(C,f)
        for i in range(12):                         # rayons
            if h==0 and i%2==0:
                x,y=[(math.cos(math.pi*2*(i+q)/12+t*.26)*330+240,math.sin(math.pi*2*(i+q)/12+t*.26)*330+144) for q in(0,1)]
                d.polygon([(240,144),x,y],fill=tuple(int(q*.72) for q in f))
        coeur(d,240,158-(18 if sous else 0),(92 if sous else 104) if h==0 else (74 if sous else 84),l,yeux=f)
        if sous: texte(d,(240,266),sous,32,l)
        a.append(im)
        im,d=neuf(S,f)
        if h==0: coeur(d,128,282,92,l,yeux=f)
        else:
            for j in range(5): d.rectangle([40,40+j*100,216,64+j*100],fill=l)
        b.append(im)
    sauver(nom+"-c",a,durees(8,2)); sauver(nom+"-s",b,durees(8,2))

def lourd():
    """Passage lourd : à demi-tempo, gros blocs verts et mâchoire qui claque."""
    a,b=[],[]
    for k in range(8):
        im,d=neuf(C,VERT_F if k%4==0 else NOIR); o=(0,46,62,70)[k%4]; c=VERT if k%4 else BLANC
        for i in range(8):
            x=i*60
            d.polygon([(x,0),(x+60,0),(x+60,60-o//3+20),(x+30,144-o),(x,60-o//3+20)],fill=c)
            d.polygon([(x,288),(x+60,288),(x+60,228+o//3-20),(x+30,144+o),(x,228+o//3-20)],fill=c)
        a.append(im)
        im,d=neuf(S,NOIR); n=(5,3,2,1)[k%4]
        for j in range(n): d.rectangle([20+j*8,544-(j+1)*104,236-j*8,544-j*104-14],fill=VERT if j%2==0 else ROSE)
        b.append(im)
    sauver("demon-lourd-c",a,durees(8,1)); sauver("demon-lourd-s",b,durees(8,1))

def pont():
    a,b=[],[]
    for k in range(16):
        im,d=neuf(C,CYAN_F)
        for j in range(14):                         # bulles qui montent
            x=(j*137+20)%470; y=300-((j*89+k*20)%320); r=6+(j%4)*5
            d.ellipse([x-r,y-r,x+r,y+r],outline=CYAN,width=3)
        coeur(d,240,150+(4 if k%8<4 else -4),58,ROSE_F if k%8<4 else ROSE,yeux=CYAN_F); a.append(im)
        im,d=neuf(S,CYAN_F)
        for j in range(12):
            x=(j*61+30)%240; y=560-((j*83+k*36)%576); r=8+(j%3)*7
            d.ellipse([x-r,y-r,x+r,y+r],outline=CYAN if j%3 else ROSE,width=3)
        b.append(im)
    sauver("demon-pont-c",a,durees(16,1)); sauver("demon-pont-s",b,durees(16,1))

def fin():
    im,d=neuf(C); coeur(d,240,120,66,ROSE,yeux=NOIR); texte(d,(240,232),"WÔZORFÔZ",44,BLANC); texte(d,(240,268),"9 ANS",22,CYAN); sauver("demon-fin-c",[im])
    im,d=neuf(S); coeur(d,128,272,70,ROSE_F,yeux=NOIR); sauver("demon-fin-s",[im])
intro();couplet();pre();montee();regard();refrain("demon-refrain",None);refrain("demon-final","9 ANS");lourd();pont();fin()
