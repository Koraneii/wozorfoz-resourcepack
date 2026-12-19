import sys, json, base64, io
sys.path.insert(0,'/home/claude')
import numpy as np
from PIL import Image
import wendigo_os as wo
from poses_wendigo import POSES
from render_mc import face_corners, _rot
d, parts = wo.charger()
R='/home/claude/wozorfoz-resourcepack/pack/assets/'
names=sorted(set(d['textures'].values()))
ims={}
for v in names:
    ns,p=v.split(':'); im=Image.open(f"{R}{ns}/textures/{p}.png").convert('RGBA'); w,h=im.size
    if h>w: im=im.crop((0,0,w,w))
    ims[v]=im
cell=max(max(im.size) for im in ims.values()); AW=cell*len(names); atlas=Image.new('RGBA',(AW,cell)); pos={}
for i,v in enumerate(names): atlas.paste(ims[v],(i*cell,0)); pos[v]=(i*cell,)+ims[v].size
buf=io.BytesIO(); atlas.save(buf,'PNG')
SH={"up":1.0,"down":0.5,"north":0.8,"south":0.8,"east":0.6,"west":0.6}
bones={}
for b,(par,P) in wo.OS.items():
    quads=[]
    for e in parts[b]:
        for face,fd in e['faces'].items():
            tex=d['textures'].get(fd['texture'][1:])
            if not tex: continue
            c=_rot(np.array(face_corners(e['from'],e['to'],face),float),e.get('rotation')); br=c[1]+c[2]-c[0]
            u0,v0,u1,v1=fd['uv']; x0,tw,th=pos[tex]
            U=lambda u:(x0+u/16*tw)/AW; V=lambda v:(v/16*th)/cell
            quads.append([round(x,3) for x in [*c[0],*c[1],*c[2],*br]]+[round(U(u0),5),round(V(v0),5),round(U(u1),5),round(V(v1),5),SH[face]])
    bones[b]={"parent":par,"pivot":P,"quads":quads}
poses={}
for n,p in POSES.items():
    _,fin=wo.poser(p,parts)
    poses[n]={k:list(v) for k,v in fin.items() if k in wo.OS}
json.dump({"atlas":'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode(),"bones":bones,"poses":poses},open('/home/claude/atelier/donnees.json','w'))
print('ok')
