import sys; sys.path.insert(0,'/home/claude')
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import modeles_grotte as mg
from render_mc import render
A='/home/claude/wozorfoz-resourcepack/pack/assets/wozorfoz/textures/item/'
mg.generer_textures()
tx=dict(mg.T)
for k,p in mg.EXTERNES.items():
    im=Image.open(A+p+'.png').convert('RGBA'); w,h=im.size
    if h>w: im=im.crop((0,0,w,w))
    tx[k]=np.array(im)
def M(els):
    return {"textures":{k:k for k in tx},"elements":els}
bg=(20,18,22)
vues=[("racines_1",dict(yaw=30,pitch=10,zoom=0.95,center=(8,2,8))),
      ("racines_2",dict(yaw=200,pitch=10,zoom=0.95,center=(8,2,8))),
      ("champignons_1",dict(yaw=30,pitch=30,zoom=2.0,center=(8,4,8))),
      ("champignons_2",dict(yaw=210,pitch=30,zoom=2.0,center=(8,4,8))),
      ("champignons_paroi",dict(yaw=200,pitch=15,zoom=1.7,center=(8,8,10))),
      ("restes_voyageur",dict(yaw=200,pitch=45,zoom=1.6,center=(8,1,8))),
      ("restes_soldat",dict(yaw=200,pitch=45,zoom=1.6,center=(8,1,8))),
      ("carcasse_suspendue",dict(yaw=210,pitch=8,zoom=0.95,center=(8,0,8))),
      ("quartier_suspendu",dict(yaw=210,pitch=8,zoom=0.95,center=(8,0,8)))]
W=Image.new('RGB',(5*360,2*400),bg); dr=ImageDraw.Draw(W); f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
for i,(n,kw) in enumerate(vues):
    im=render(M(mg.MODELES[n]()),tx,size=360,bg=bg,**kw)
    x,y=(i%5)*360,(i//5)*400
    W.paste(im,(x,y+30)); dr.text((x+10,y+6),n,fill=(220,210,190),font=f)
# marques
row=Image.new('RGB',(9*200,230),(92,88,84))
d2=ImageDraw.Draw(row)
for i,n in enumerate(mg.MARQUES):
    t=Image.fromarray(mg.T[n]).resize((192,192),Image.NEAREST)
    row.paste(t,(i*200+4,30),t); d2.text((i*200+6,4),n,fill=(255,255,255),font=f)
row.save('/home/claude/apercu_marques.png')
x,y=4*360,400
W.save('/home/claude/apercu_grotte.png')
