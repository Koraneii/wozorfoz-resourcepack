"""Visuels de la jauge d'ambiance (écrans latéraux 8×17 cartes) : jauge-00 à jauge-10, deux images."""
from PIL import Image,ImageDraw,ImageFont
F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; W,H=256,544; NOIR=(10,6,14)
P=[(40,90,230),(110,60,235),(180,50,225),(235,50,190),(255,60,110)]
def c(i): x=i/9*4; k=min(3,int(x)); f=x-k; return tuple(int(a+(b-a)*f) for a,b in zip(P[k],P[k+1]))
T=lambda d,xy,s,t,co: d.text(xy,s,font=ImageFont.truetype(F,t),fill=co,anchor="mm")
for n in range(11):
    ims=[]
    for k in range(2):
        im=Image.new("RGB",(W,H),NOIR); d=ImageDraw.Draw(im); y=(0,-8)[k]
        T(d,(W//2,44+y),"SAUTEZ !" if n<10 else "OUI !",42,(248,244,250) if k==0 else c(max(0,n-1)))
        for i in range(10):
            yb=520-i*42; m=34-i*1.5
            if i<n: d.rectangle([m,yb-34,W-m,yb],fill=c(i))
            else: d.rectangle([m,yb-34,W-m,yb],outline=(58,46,72),width=3)
        if n<10: d.polygon([(W//2-22,520-n*42-6),(W//2,520-n*42-28-(0 if k else 4)),(W//2+22,520-n*42-6)],fill=(248,244,250))
        ims.append(im.resize((W*4,H*4),Image.NEAREST).convert("P",palette=Image.ADAPTIVE,colors=32))
    ims[0].save(f"jauge-{n:02d}.gif",save_all=True,append_images=ims[1:],duration=[500,500],loop=0,disposal=1)
