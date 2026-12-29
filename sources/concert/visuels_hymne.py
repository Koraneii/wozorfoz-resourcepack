"""Visuels de l'hymne officiel, « Pour que vive l'Empire ». Drapeau et engrenage de l'Empire, couleurs de la charte.
Aplats francs, mouvements lents, aucun clignotement. Durées calées sur le tempo de chaque partie du morceau."""
import math, os, glob
from PIL import Image, ImageDraw, ImageFont
OUT="ecrans_hymne"; os.makedirs(OUT,exist_ok=True); C,S=(480,288),(256,544)
F="PlayfairDisplay_800ExtraBold.ttf"
BRUN=(75,42,18); ROUGE=(195,32,24); ORANGE=(236,124,19); OR=(236,178,92); NUIT=(24,12,8); BORD=(92,14,14); CREME=(250,236,206); BRUN_F=(44,24,12)
def texte(d,xy,s,t,c): d.text(xy,s,font=ImageFont.truetype(F,t),fill=c,anchor="mm")
def neuf(t,f=NUIT): im=Image.new("RGB",t,f); return im,ImageDraw.Draw(im)
def durees(n,total): b=[round(i*total*20/n) for i in range(n+1)]; return [b[i+1]-b[i] for i in range(n)]
def sauver(nom,ims,tk=None):
    big=[i.resize((i.width*4,i.height*4),Image.NEAREST).convert("P",palette=Image.ADAPTIVE,colors=32) for i in ims]
    if tk: big[0].save(f"{OUT}/{nom}.gif",save_all=True,append_images=big[1:],duration=[t*50 for t in tk],loop=0,disposal=1,optimize=False)
    else: big[0].save(f"{OUT}/{nom}.png")
def dents(x,y,r,rot=0):
    """Les dix dents de l'engrenage impérial, chacune en polygone."""
    L=[]
    for i in range(10):
        a=rot+i*math.tau/10-math.pi/2+math.pi/10; p=[]
        for da,k in((-.20,.70),(-.115,1),(.115,1),(.20,.70)): p.append((x+r*k*math.cos(a+da),y+r*k*math.sin(a+da)))
        L.append(p)
    return L
def engrenage(d,x,y,r,fer,fond,rot=0,allumees=None,eteint=None):
    for i,p in enumerate(dents(x,y,r,rot)): d.polygon(p,fill=fer if allumees is None or i<allumees else eteint)
    e=lambda k,c: d.ellipse([x-r*k,y-r*k,x+r*k,y+r*k],fill=c)
    e(.76,fer); e(.50,fond); e(.25,fer)
def rayons(d,x,y,rot,c,n=10,R=700,part=.5):
    for i in range(n):
        a=rot+i*math.tau/n; w=math.tau/n*part/2; d.polygon([(x,y),(x+R*math.cos(a-w),y+R*math.sin(a-w)),(x+R*math.cos(a+w),y+R*math.sin(a+w))],fill=c)
def drapeau(t,vertical=False):
    """Le drapeau : champ rouge, deux bandes orange, disque et engrenage. Vertical : en bannière."""
    l,h=(t[1],t[0]) if vertical else t; im,d=neuf((l,h),ROUGE); u=h/52
    for y in(13,32): d.rectangle([0,y*u,l,(y+7)*u],fill=ORANGE)
    r=h*.5; d.ellipse([l/2-r*1.1,h/2-r*1.1,l/2+r*1.1,h/2+r*1.1],fill=ORANGE); engrenage(d,l/2,h/2,r*.97,BRUN,ORANGE)
    return im.transpose(Image.ROTATE_90) if vertical else im
def onde(src,t,k,n,amp,pas,vertical=False,longueur=240):
    """Ondulation par bandes, avec une ombre franche dans les creux."""
    im,_=neuf(t); m=drapeau_sombre[id(src)]
    for q in range(0,t[1] if vertical else t[0],pas):
        ph=math.tau*(q/longueur-k/n); dec=round(amp*math.sin(ph)*(.35+.65*q/(t[1] if vertical else t[0]))/2)*2; s=m if math.cos(ph)<-.55 else src
        if vertical: im.paste(s.crop((0,q,s.width,q+pas)),((t[0]-s.width)//2+dec,q))
        else: im.paste(s.crop((q,0,q+pas,s.height)),(q,(t[1]-s.height)//2+dec))
    return im
drapeau_sombre={}
def ombre(im):
    drapeau_sombre[id(im)]=im.point(lambda v:int(v*.74)); return im
DC=ombre(drapeau((480,248))); DS=ombre(drapeau((200,544),True))

def aube():
    """0:00 à 0:18 : la nuit, puis l'engrenage se lève comme un soleil. L'accord de 0:04,8 allume l'horizon."""
    a,b=[],[]; n=30
    for k in range(n):
        p=max(0,(k-7)/(n-8)); ciel=NUIT if k<8 else BRUN_F if k<16 else BORD
        im,d=neuf(C,ciel); y=300-p*156; r=92
        if k>=12: rayons(d,240,232,math.pi/10,BORD if k<16 else ROUGE,10,520,.42)
        if k>=8: d.ellipse([240-r*1.12,y-r*1.12,240+r*1.12,y+r*1.12],fill=ORANGE); engrenage(d,240,y,r,BRUN,ORANGE,k*math.pi/60)
        d.rectangle([0,232,480,288],fill=NUIT)
        if k>=8: w=min(240,(k-7)*22); d.rectangle([240-w,230,240+w,234],fill=OR)
        a.append(im)
        im,d=neuf(S,NUIT); h=0 if k<8 else min(544,(k-7)*26)
        for i,(x,l) in enumerate(((48,28),(128,56),(208,28))):
            hh=max(0,h-abs(x-128)*.9); d.rectangle([x-l//2,544-hh,x+l//2,544],fill=ORANGE if i==1 else ROUGE)
        b.append(im)
    dur=[8]*0+durees(n,18.14); sauver("hymne-aube-c",a,dur); sauver("hymne-aube-s",b,dur)
def flotte():
    a=[onde(DC,C,k,12,14,16) for k in range(12)]; b=[onde(DS,S,k,12,16,16,True,272) for k in range(12)]
    dur=durees(12,3.5555); sauver("hymne-drapeau-c",a,dur); sauver("hymne-drapeau-s",b,dur)
def veille():
    """0:39 à 1:04 : l'engrenage au trait, qui avance d'un cran par temps ; des braises montent."""
    a,b=[],[]; n=16
    et=[(37,60),(92,28),(66,150),(40,236),(120,250),(150,70),(330,52),(390,28),(436,92),(412,170),(350,250),(446,244)]
    for k in range(n):
        im,d=neuf(C); 
        for i,(x,y) in enumerate(et): r=3 if (i*5+k)%8<5 else 1; d.rectangle([x-r,y-r,x+r,y+r],fill=OR if r==3 else BRUN)
        rot=(k%4)*math.tau/40
        for p in dents(240,144,112,rot): d.line(p,fill=OR,width=5,joint="curve")
        L=dents(240,144,112,rot)
        for i in range(10): d.line([L[i][3],L[(i+1)%10][0]],fill=OR,width=5)
        d.ellipse([184,88,296,200],outline=OR,width=5); d.ellipse([220,124,260,164],fill=ORANGE if k%4<2 else ROUGE); a.append(im)
        im,d=neuf(S)
        for j in range(9):
            x=((j*89+30)%196)+30; y=560-((j*67+k*34)%578); q=5 if j%3 else 8; c=(OR,ORANGE,ROUGE)[j%3]; d.polygon([(x,y-q*1.6),(x+q,y),(x,y+q*1.6),(x-q,y)],fill=c)
        b.append(im)
    dur=durees(n,.8004*16); sauver("hymne-veille-c",a,dur); sauver("hymne-veille-s",b,dur)
def annees():
    """1:07 à 1:31 : une année par mesure, puis deux ; à chaque année une dent de l'engrenage s'allume."""
    a,b=[],[]; tk=[]; m=3.0
    for i in range(10):
        im,d=neuf(C,BORD); engrenage(d,132,144,112,OR,BORD,0,i+1,BRUN); d.rectangle([262,196,458,202],fill=ORANGE); texte(d,(360,140),str(2018+i),84,CREME)
        d.rectangle([0,0,480,10],fill=ORANGE); d.rectangle([0,278,480,288],fill=ORANGE); a.append(im)
        im,d=neuf(S,BORD)
        for j in range(10): y=500-j*50; d.rectangle([64 if j<=i else 100,y-14,192 if j<=i else 156,y+14],fill=(ORANGE if j%2 else OR) if j<=i else BRUN)
        b.append(im); tk.append(m if i<6 else m/2)
    bn=[0]; [bn.append(bn[-1]+x*20) for x in tk]; dur=[round(bn[i+1])-round(bn[i]) for i in range(10)]
    sauver("hymne-annees-c",a,dur); sauver("hymne-annees-s",b,dur)
def devise():
    """1:32 à 1:43 : le titre de l'hymne, mot à mot, sur la montée."""
    a,b=[],[]; mots=[(0,()),(5.95,("POUR QUE",)),(8.05,("POUR QUE","VIVE")),(9.9,("POUR QUE","VIVE","L'EMPIRE"))]; ins=[0,2,4]+[x[0] for x in mots[1:]]+[12.03]
    for k,t in enumerate(ins[:-1]):
        M=[m for q,m in mots if q<=t][-1]; im,d=neuf(C)
        if not M: r=(10,18,26)[k]; d.polygon([(240,144-r*1.6),(240+r,144),(240,144+r*1.6),(240-r,144)],fill=(ROUGE,ORANGE,OR)[k])
        for m,y,s,c in zip(M,(62,132,214),(50,64,82),(OR,OR,CREME)): texte(d,(240,y),m,s,c)
        a.append(im); im,d=neuf(S); h=40+k*46; d.rectangle([122,272-h,134,272+h],fill=(ROUGE,ORANGE,OR,OR,OR,CREME)[k]); d.polygon([(128,232),(150,272),(128,312),(106,272)],fill=ORANGE); b.append(im)
    q=[round(x*20) for x in ins]; dur=[q[i+1]-q[i] for i in range(6)]; sauver("hymne-devise-c",a,dur); sauver("hymne-devise-s",b,dur)
def gloire():
    a,b=[],[]; n=8
    for k in range(n):
        ro=k/n*math.tau/10; im,d=neuf(C,ROUGE); rayons(d,240,144,ro,ORANGE); d.ellipse([110,14,370,274],fill=OR); engrenage(d,240,144,118,BRUN,OR,ro); a.append(im)

    sauver("hymne-gloire-c",a,durees(n,3.4305))  # côtés : hymne-drapeau-s
def fin():
    im,d=neuf(C,BORD); im.paste(drapeau((192,96)),(144,28)); d.rectangle([140,24,340,128],outline=OR,width=4)
    texte(d,(240,172),"WÔZORFÔZ",56,CREME); texte(d,(240,236),"2018 – 2027",32,OR); sauver("hymne-fin-c",[im])
    im,d=neuf(S,BORD); d.ellipse([28,172,228,372],fill=ORANGE); engrenage(d,128,272,90,BRUN,ORANGE); d.rectangle([0,0,256,14],fill=ORANGE); d.rectangle([0,530,256,544],fill=ORANGE); sauver("hymne-fin-s",[im])
aube();flotte();veille();annees();devise();gloire();fin()
fs=sorted(glob.glob(OUT+"/*-c.*")); P=Image.new("RGB",(1210,len(fs)*104),(90,90,90))
for j,f in enumerate(fs):
    for g,w,x0 in((f,160,0),(f.replace("-c.","-s.").replace("gloire","drapeau"),45,970)):
        im=Image.open(g); n=getattr(im,"n_frames",1)
        for i in range(6 if w==160 else 5): im.seek(min(n-1,i*n//(6 if w==160 else 5) if n>10 or w==45 else min(i*2,n-1) if n>6 else i)); P.paste(im.convert("RGB").resize((w,96)),(x0+i*(w+1),j*104+4))
P.save("planche.png")
