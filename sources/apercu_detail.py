import sys; sys.path.insert(0,'/home/claude')
import numpy as np, json
from PIL import Image, ImageDraw, ImageFont
import wendigo_v2 as w2, textures_v2 as t2m
from render_mc import render
A='/home/claude/wozorfoz-resourcepack/pack/assets/wozorfoz/textures/item/nature/'
tx=t2m.generer(A+'wendigo_bois_sombre.png')
tx['bois_sombre']=np.array(Image.open(A+'wendigo_bois_sombre.png').convert('RGBA'))
tx['sol']=t2m.uni((54,48,42))
parts=w2.construire(w2.MELANGE); els=t2m.densifier([e for v in parts.values() for e in v])
sol={"from":[-8,-0.01,-4],"to":[28,0,20],"faces":{"up":{"texture":"#sol","uv":[0,0,16,16]}}}
M={"textures":{k:k for k in tx},"elements":els+[sol]}
S=400
W=Image.new('RGB',(S*3,S*2),(24,22,26))
for i,(yaw,pitch,zoom,cen) in enumerate(((20,8,1.3,(11,13,8)),(90,4,1.3,(11,13,8)),(-160,8,1.3,(11,13,8)),
                                         (35,12,4.2,(15.5,16.5,8)),(80,5,4.2,(15.5,16.5,8)),(30,10,2.6,(11,11,8)))):
    W.paste(render(M,tx,size=S,yaw=yaw,pitch=pitch,zoom=zoom,center=cen,bg=(24,22,26)),((i%3)*S,(i//3)*S))
W.save('/home/claude/apercu_detail.png')
