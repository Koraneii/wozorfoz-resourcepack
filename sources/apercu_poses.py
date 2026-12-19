import sys; sys.path.insert(0,'/home/claude')
import numpy as np, json, copy
from PIL import Image, ImageDraw, ImageFont
import wendigo_os as wo
from render_mc import render
from poses_wendigo import POSES
d,parts=wo.charger()
A='/home/claude/wozorfoz-resourcepack/pack/assets/wozorfoz/textures/'
tx={}
for k,v in d['textures'].items():
    ns,p=v.split(':'); im=Image.open(A+p.split('item/',1)[1].join(['item/',''])+'.png' if False else f"/home/claude/wozorfoz-resourcepack/pack/assets/{ns}/textures/{p}.png").convert('RGBA')
    w,h=im.size
    if h>w: im=im.crop((0,0,w,w))
    tx[v.split('/')[-1]]=np.array(im)
def scene(pose):
    W,_=wo.poser(pose,parts); els=[]
    for k,lst in parts.items():
        for e in lst:
            e2=copy.deepcopy(e); e2['M']=W[k].tolist(); els.append(e2)
    # sol
    els.append({"from":[-6,-0.01,-2],"to":[26,0,18],"faces":{"up":{"texture":"#sol","uv":[0,0,16,16]}}})
    return {"textures":dict(d['textures'],sol='sol'),"elements":els}
g=np.zeros((16,16,4),np.uint8); g[...]=(70,60,50,255); tx['sol']=g
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
noms=sys.argv[1:] or list(POSES)
W=Image.new('RGB',(450*len(noms),460),(30,28,34)); dr=ImageDraw.Draw(W)
for i,n in enumerate(noms):
    im=render(scene(POSES[n]),tx,size=450,yaw=20,pitch=8,zoom=1.35,center=(11,11,8),bg=(30,28,34))
    W.paste(im,(i*450,10)); dr.text((i*450+10,8),n,fill=(230,220,200),font=f)
W.save('/home/claude/apercu_poses.png')
