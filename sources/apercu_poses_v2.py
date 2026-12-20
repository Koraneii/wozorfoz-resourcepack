import sys; sys.path.insert(0,'/home/claude')
import numpy as np, copy
from PIL import Image, ImageDraw, ImageFont
import wendigo_os as wo, wendigo_v2 as w2, textures_v2 as t2
from render_mc import render
from poses_wendigo import POSES
A='/home/claude/wozorfoz-resourcepack/pack/assets/wozorfoz/textures/item/nature/'
parts=w2.construire(w2.MELANGE); parts['bassin']=[]
for o,(par,_) in list(wo.OS.items()): wo.OS[o]=(par,tuple(float(v) for v in w2.PIVOTS[o]))
t2.densifier([e for o in wo.OS for e in parts[o]])
tx=t2.generer(A+'wendigo_bois_sombre.png'); g=np.zeros((16,16,4),np.uint8); g[...]=(70,60,50,255); tx['sol']=g
def scene(pose):
    import poses_wendigo as pw
    W,_=wo.poser(pw.ajuster(pose,parts,wo.poser),parts); els=[]
    for k,lst in parts.items():
        for e in lst:
            e2=copy.deepcopy(e); e2['M']=W[k].tolist(); els.append(e2)
    els.append({"from":[-6,-0.01,-2],"to":[28,0,18],"faces":{"up":{"texture":"#sol","uv":[0,0,16,16]}}})
    return {"textures":{k:k for k in tx},"elements":els}
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
noms=sys.argv[1:] or list(POSES)
S=300; cols=5; rows=(len(noms)+cols-1)//cols
W=Image.new('RGB',(S*cols,S*2*rows),(30,28,34)); dr=ImageDraw.Draw(W)
for i,n in enumerate(noms):
    x,y=(i%cols)*S,(i//cols)*2*S
    W.paste(render(scene(POSES[n]),tx,size=S,yaw=20,pitch=8,zoom=1.2,center=(12,12,8),bg=(30,28,34)),(x,y))
    W.paste(render(scene(POSES[n]),tx,size=S,yaw=-90,pitch=5,zoom=1.2,center=(12,12,8),bg=(30,28,34)),(x,y+S))
    dr.text((x+8,y+6),n,fill=(230,220,200),font=f)
W.save('/home/claude/apercu_poses_v2.png')
