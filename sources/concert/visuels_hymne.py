"""Visuels de l'hymne officiel, « Pour que vive l'Empire », version fluide : 10 images par seconde (20 pour les petits détails).
Un mur entier qui bouge à cette cadence demanderait trop de cartes : on limite donc la surface en mouvement, et les mouvements
sont périodiques, calés sur les tuiles de 128 px, pour que les mêmes cartes resservent (réserve WzEcrans : 2048)."""
import math, os, glob, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
OUT="ecrans_hymne"; shutil.rmtree(OUT,ignore_errors=True); os.makedirs(OUT); C,S=(1920,1152),(1024,2176)
F="PlayfairDisplay_800ExtraBold.ttf"
BRUN=(75,42,18); ROUGE=(195,32,24); ORANGE=(236,124,19); OR=(236,178,92); NUIT=(24,12,8); BORD=(92,14,14); CREME=(250,236,206); BRUN_F=(44,24,12)
ROUGE_O=(144,24,18); ORANGE_O=(176,92,14); PAL=[BRUN,ROUGE,ORANGE,OR,NUIT,BORD,CREME,BRUN_F,ROUGE_O,ORANGE_O]
mel=lambda a,b,k: tuple(round(x+(y-x)*k) for x,y in zip(a,b))
FONDUS=[mel(NUIT,c,k/6) for c in(OR,CREME) for k in range(1,6)]; PAL+=FONDUS
PI=Image.new("P",(1,1)); PI.putpalette(sum((list(c) for c in PAL),[])+[0]*(768-3*len(PAL)))
doux=lambda x: (lambda v:v*v*(3-2*v))(max(0,min(1,x)))
def police(t): return ImageFont.truetype(F,t)
def neuf(t,f=NUIT): im=Image.new("RGB",t,f); d=ImageDraw.Draw(im); d.fontmode="1"; return im,d
def texte(d,xy,s,t,c,a="mm"): d.text(xy,s,font=police(t),fill=c,anchor=a)
def sauver(nom,ims,tk=None):
    """tk : durée de chaque image en ticks. Les images identiques qui se suivent sont réunies."""
    P=[i.quantize(palette=PI,dither=0) for i in ims]
    if not tk: P[0].save(f"{OUT}/{nom}.png"); return
    G=[P[0]]; D=[tk[0]]
    for p,t in zip(P[1:],tk[1:]):
        if p.tobytes()==G[-1].tobytes(): D[-1]+=t
        else: G.append(p); D.append(t)
    G[0].save(f"{OUT}/{nom}.gif",save_all=True,append_images=G[1:],duration=[t*50 for t in D],loop=0,disposal=1,optimize=False)
def dents(x,y,r,rot=0):
    L=[]
    for i in range(10):
        a=rot+i*math.tau/10-math.pi/2+math.pi/10; L.append([(x+r*k*math.cos(a+da),y+r*k*math.sin(a+da)) for da,k in((-.20,.70),(-.115,1),(.115,1),(.20,.70))])
    return L
def engrenage(d,x,y,r,fer,fond,rot=0):
    for p in dents(x,y,r,rot): d.polygon(p,fill=fer)
    for k,c in((.76,fer),(.50,fond),(.25,fer)): d.ellipse([x-r*k,y-r*k,x+r*k,y+r*k],fill=c)
def rayons(d,x,y,rot,c,n=10,R=2800,part=.5):
    for i in range(n):
        a=rot+i*math.tau/n; w=math.tau/n*part/2; d.polygon([(x,y),(x+R*math.cos(a-w),y+R*math.sin(a-w)),(x+R*math.cos(a+w),y+R*math.sin(a+w))],fill=c)
def ecusson(d,x,y,r): d.ellipse([x-r*1.07,y-r*1.07,x+r*1.07,y+r*1.07],fill=BRUN); d.ellipse([x-r,y-r,x+r,y+r],fill=ORANGE); engrenage(d,x,y,r*.88,BRUN,ORANGE)

N_FLOT=36; LAMBDA=6*128              # l'onde avance d'une tuile toutes les 6 images : les colonnes de cartes se répètent
def bande(t,k,haut,amp,vertical=False):
    """Champ rouge et deux bandes orange qui ondulent ; l'écusson reste fixe par-dessus."""
    L,H=(t[1],t[0]) if vertical else t; x=np.arange(L); ph=math.tau*(((x*N_FLOT-k*LAMBDA)%(LAMBDA*N_FLOT))/(LAMBDA*N_FLOT))
    y=np.arange(H)[:,None]-np.round(amp*np.sin(ph)).astype(int)[None,:]-(H-haut)//2; u=haut/52; som=(np.cos(ph)<-.5)[None,:]
    im=np.empty((H,L,3),np.uint8); im[:]=NUIT; dans=(y>=0)&(y<haut); fil=dans&(((y>=13*u)&(y<20*u))|((y>=32*u)&(y<39*u)))
    for m,a,b in((dans&~fil,ROUGE,ROUGE_O),(fil,ORANGE,ORANGE_O)): im[m&~som]=a; im[m&som]=b
    return Image.fromarray(im.transpose(1,0,2).copy() if vertical else im)
def drapeau():
    a,b=[],[]
    for k in range(N_FLOT):
        im=bande(C,k,960,52); ecusson(ImageDraw.Draw(im),960,576,330); a.append(im)
        im=bande(S,k,800,52,True); ecusson(ImageDraw.Draw(im),512,1088,300); b.append(im)
    sauver("hymne-drapeau-c",a,[2]*N_FLOT); sauver("hymne-drapeau-s",b,[2]*N_FLOT)
def aube():
    """0:00 à 0:18. À 0:04,75 (tick 95) l'horizon s'allume ; à 0:07,5 le lever commence et ralentit en fin de course."""
    a,b,tk=[NUITC:=neuf(C)[0]],[neuf(S)[0]],[95]; n=134; r=330
    for k in range(n):
        t=95+k*2; p=1-(1-min(1,max(0,(t-105)/250)))**1.7; ciel=NUIT if t<150 else BRUN_F if t<221 else BORD
        im,d=neuf(C,ciel); y=1290-p*640
        if t>=150: rayons(d,960,920,math.pi/10,BRUN_F if t<150 else mel(BRUN_F,BORD,1) if t<221 else ROUGE,10,2400,.42)
        d.ellipse([960-r*1.12,y-r*1.12,960+r*1.12,y+r*1.12],fill=ORANGE); engrenage(d,960,y,r,BRUN,ORANGE)
        d.rectangle([0,920,1920,1152],fill=NUIT); w=960*doux(k/45); d.rectangle([960-w,912,960+w,928],fill=OR); a.append(im)
        im,d=neuf(S); h=2176*doux(k/125)
        for x,l,q in((192,112,.72),(512,224,1),(832,112,.72)): d.rectangle([x-l//2,2176-h*q,x+l//2,2176],fill=ORANGE if q==1 else ROUGE)
        b.append(im); tk.append(2)
    sauver("hymne-aube-c",a,tk); sauver("hymne-aube-s",b,tk)
def veille():
    """0:36 à 1:07 : l'engrenage au trait tourne d'une dent tous les 4 temps ; sur les côtés, des braises montent."""
    a,b=[],[]; n=32; et=[(148,240),(368,112),(200,960),(300,560),(330,1060),(1620,208),(1560,112),(1744,368),(1700,680),(1500,1020),(1790,976)]
    for k in range(n):
        im,d=neuf(C)
        for i,(x,y) in enumerate(et): q=6+10*abs(math.sin(math.pi*(k//4*4/n+i*.37))); q=round(q/4)*4; d.polygon([(x,y-q),(x+q,y),(x,y+q),(x-q,y)],fill=OR)
        L=dents(960,576,400,k/n*math.tau/10); cont=[p for q in L for p in q]; d.line(cont+cont[:2],fill=OR,width=18,joint="curve")
        d.ellipse([760,376,1160,776],outline=OR,width=18); d.ellipse([890,506,1030,646],fill=ORANGE); a.append(im)
    m=128                                             # 4 px par tick, retour après 4 tuiles
    for k in range(m):
        im,d=neuf(S)
        for col,dep,q,c in((1,0,28,OR),(3,310,18,ROUGE),(4,150,34,ORANGE),(6,420,22,OR)):
            x=col*128+64
            for j in range(-1,6): y=j*512+dep-k*4; d.polygon([(x,y-q*1.6),(x+q,y),(x,y+q*1.6),(x-q,y)],fill=c)
        b.append(im)
    sauver("hymne-veille-c",a,[2]*n); sauver("hymne-veille-s",b,[1]*m)
def annees():
    """1:07 à 1:31 : à chaque année, le dernier chiffre défile, une dent sort de l'engrenage, une barre s'étire ; un filet mesure le temps."""
    bn=[round(x*20) for x in(0,3,6,9,12,15,18,19.5,21,22.5,24)]; a,b,tk=[],[],[]; f=police(330); FX=1060
    lp=f.getlength("202"); T=8
    for i in range(10):
        dur=bn[i+1]-bn[i]; t=0
        while t<dur:
            pas=1 if t<T else min(2,dur-t); p=doux((t+1)/T); im,d=neuf(C,BORD); x,y,r=530,576,430
            L=dents(x,y,r)
            for j,q in enumerate(L):
                d.polygon(q,fill=BRUN)
                if j<i or j==i: 
                    e=p if j==i else 1; d.polygon([(x+(X-x)*(.70+(1-.70)*e if abs(math.hypot(X-x,Y-y)-r)<1 else 1),y+(Y-y)*(.70+.30*e if abs(math.hypot(X-x,Y-y)-r)<1 else 1)) for X,Y in q],fill=OR)
            for q,c in((.76,OR),(.50,BORD),(.25,OR)): d.ellipse([x-r*q,y-r*q,x+r*q,y+r*q],fill=c)
            an=2018+i; vieux=an-1; bas=690
            fen=Image.new("RGB",(840,400),BORD); fd=ImageDraw.Draw(fen); fd.fontmode="1"; X=0
            for g,(cn,cv) in enumerate(zip(str(an),str(vieux))):
                w=max(f.getlength(cn),f.getlength(cv) if i else 0)
                if cn==cv or i==0: fd.text((X,320),cn,font=f,fill=CREME,anchor="ls")
                else: fd.text((X,320+400*(1-p)),cn,font=f,fill=CREME,anchor="ls"); fd.text((X,320-400*p),cv,font=f,fill=CREME,anchor="ls")
                X+=round({"2":160,"0":190,"1":150}.get(cn,180)) if g<3 else 0
            im.paste(fen,(FX,370)); d.rectangle([FX,800,FX+740,824],fill=BRUN); d.rectangle([FX,800,FX+740*(t+pas)/dur,824],fill=ORANGE)
            d.rectangle([0,0,1920,40],fill=ORANGE); d.rectangle([0,1112,1920,1152],fill=ORANGE); a.append(im)
            im,d=neuf(S,BORD)
            for j in range(10):
                Y=1984-j*200; d.rectangle([400,Y-56,624,Y+56],fill=BRUN); e=1 if j<i else p if j==i else 0
                if e: w=112+144*e; d.rectangle([512-w,Y-56,512+w,Y+56],fill=ORANGE if j%2 else OR)
            b.append(im); tk.append(pas); t+=pas
    sauver("hymne-annees-c",a,tk); sauver("hymne-annees-s",b,tk)
def devise():
    """1:32 à 1:43 : le titre de l'hymne se révèle mot à mot, en fondu, sur la montée."""
    M=[(119,"POUR QUE",240,200,OR),(161,"VIVE",520,256,OR),(198,"L'EMPIRE",860,328,CREME)]; a,b,tk=[],[],[]; t=0
    while t<241:
        im,d=neuf(C); g=1-doux((t-107)/12)
        if g>.05: r=(24+90*doux(t/107))*g; d.polygon([(960,576-r*1.6),(960+r,576),(960,576+r*1.6),(960-r,576)],fill=ROUGE if t<50 else ORANGE)
        for t0,s,y,h,c in M:
            k=min(6,(t-t0)//2+1)
            if k>=1: texte(d,(960,y),s,h,mel(NUIT,c,k/6))
        a.append(im); im,d=neuf(S); h=90+950*doux(t/235)
        d.rectangle([496,1088-h,528,1088+h],fill=OR); d.polygon([(512,928),(600,1088),(512,1248),(424,1088)],fill=ORANGE); b.append(im); tk.append(min(2,241-t)); t+=2
    sauver("hymne-devise-c",a,tk); sauver("hymne-devise-s",b,tk)
def gloire():
    """Apothéose : rayons fixes, l'engrenage tourne. Les côtés reprennent hymne-drapeau-s."""
    a=[]; n=28
    for k in range(n):
        im,d=neuf(C,ROUGE); rayons(d,960,576,math.pi/20,ORANGE,20); d.ellipse([510,126,1410,1026],fill=OR); d.ellipse([500,116,1420,1036],outline=BRUN,width=22); engrenage(d,960,576,385,BRUN,OR,k/n*math.tau/10); a.append(im)
    sauver("hymne-gloire-c",a,[2]*n)
def fin():
    im,d=neuf(C,BORD); d.rectangle([540,96,1380,528],fill=OR); d.rectangle([556,112,1364,512],fill=ROUGE)
    for y in(212,358): d.rectangle([556,y,1364,y+54],fill=ORANGE)
    ecusson(d,960,312,172); texte(d,(960,690),"WÔZORFÔZ",224,CREME); texte(d,(960,944),"2018 – 2027",128,OR); sauver("hymne-fin-c",[im])
    im,d=neuf(S,BORD); ecusson(d,512,1088,400); d.rectangle([0,0,1024,56],fill=ORANGE); d.rectangle([0,2120,1024,2176],fill=ORANGE); sauver("hymne-fin-s",[im])
for f in(aube,drapeau,veille,annees,devise,gloire,fin): f()
fs=sorted(glob.glob(OUT+"/*-c.*")); P=Image.new("RGB",(1210,len(fs)*104),(90,90,90))
for j,f in enumerate(fs):
    for g,w,x0,q in((f,160,0,6),(f.replace("-c.","-s.").replace("gloire","drapeau"),45,970,5)):
        im=Image.open(g); n=getattr(im,"n_frames",1)
        for i in range(q): im.seek(min(n-1,(i*2+1)*n//(2*q))); P.paste(im.convert("RGB").resize((w,96)),(x0+i*(w+1),j*104+4))
P.save("planche.png")
