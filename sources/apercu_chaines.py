import sys
sys.path.insert(0,'/home/claude')
import modeles_couronne as mc, modeles_sanctuaire as ms, modeles_porte_fragments as mp, chaines_porte as cp
from render_mc import render
from PIL import Image, ImageDraw, ImageFont
import numpy as np
ms.textures('/home/claude/wozorfoz-resourcepack/pack/assets/wozorfoz'); ms.textures_autel()
y,x=np.mgrid[0:32,0:32]; b=np.zeros((32,32,4),np.uint8); v=0.8+0.2*np.sin(x/3+np.sin(y/4))
b[...,0]=np.clip(150*v,0,255); b[...,1]=np.clip(14*v,0,255); b[...,2]=np.clip(12*v,0,255); b[...,3]=255; ms.T['braise']=b
v2=ms._pierre(64,77).astype(float); v2[...,:3]*=0.75; ms.T['vantail_nu']=v2.astype(np.uint8)
ms.T['fer_chaine']=cp.fer_chaine()
g=np.zeros((16,16,4),np.uint8); g[...]=(170,140,60,255); ms.T['sceau_or']=g
tx=dict(ms.T)
pn=ms._pierre(64,31).astype(float); pn[...,:3]*=0.55; pn=pn.astype(np.uint8)
for k in ('brique','poli','pierre_nue','pierre_dessus','bougie','meche'):
    tx.setdefault(k,pn)
fr=mp.vantaux()
base=mp.cadre()
plaque=[e for e in mp.sceau_et_chaines() if e['faces'][list(e['faces'])[0]]['texture']=='#poli']
def scene(ch):
    e=list(base)+plaque+mp.sceau()+ch
    for els,_ in fr: e+=els
    for el in e:
        for fd in el['faces'].values(): tx.setdefault(fd['texture'][1:],pn)
    return {"textures":{k:k for k in tx},"elements":e}
bg=(16,14,18)
props=[("Actuelle",[e for e in mp.sceau_et_chaines() if e not in plaque]),("A — X de vrais maillons",cp.proposition_a()),
       ("B — tirants qui tiennent le sceau",cp.proposition_d()),("C — bandes rivetées + cadenas",cp.proposition_c())]
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',20)
W=Image.new('RGB',(4*480,2*480+40),bg); d=ImageDraw.Draw(W)
for i,(n,ch) in enumerate(props):
    a=render(scene(ch),tx,size=480,yaw=200,pitch=6,zoom=0.6,center=(24,30,8),bg=bg)
    z=render(scene(ch),tx,size=480,yaw=215,pitch=10,zoom=1.5,center=(24,26,4),bg=bg)
    W.paste(a,(i*480,40)); W.paste(z,(i*480,520)); d.text((i*480+10,10),n,fill=(230,210,170),font=f)
W.save('/home/claude/apercu_chaines.png')
print([len(c) for _,c in props])
