"""Spot encastré de WzFacade : une platine sombre à collerette ronde, et une lentille à part, teintée et de luminosité réglable."""
import json, os
import numpy as np
from PIL import Image
A=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"pack","assets","wozorfoz")
T=f"{A}/textures/item/spot_sol"; M=f"{A}/models/item/spot_sol"
os.makedirs(T,exist_ok=True); os.makedirs(M,exist_ok=True)
n=32; y,x=np.mgrid[0:n,0:n]; r=np.hypot(x-15.5,y-15.5); rng=np.random.default_rng(4)
p=np.zeros((n,n,4),np.uint8); p[...,3]=255
g=46+rng.integers(-4,5,(n,n))                       # platine
g=np.where((x<1)|(y<1)|(x>30)|(y>30),30,g)
g=np.where(r<13,86+rng.integers(-6,7,(n,n)),g)      # collerette
g=np.where((r>=12.2)&(r<13),112,g); g=np.where(r<10.6,24,g)
for a in(4,27):
    for b in(4,27): g[a-1:a+1,b-1:b+1]=98           # vis
p[...,:3]=np.stack([g,g,np.minimum(255,g*1.06)],-1).astype(np.uint8)
Image.fromarray(p).save(f"{T}/platine.png")
l=np.zeros((n,n,4),np.uint8); l[...,3]=np.where(r<=15.6,255,0)      # la lentille remplit sa texture
v=np.clip(255-(r/15.6)**2*70-np.where(np.abs(r-9)<.9,28,0),0,255); l[...,:3]=v[...,None].astype(np.uint8)
Image.fromarray(l).save(f"{T}/lentille.png")
fixe={"fixed":{"rotation":[0,0,0],"translation":[0,0,0],"scale":[1,1,1]}}
cote={"uv":[0,0,16,1],"texture":"#p"}
json.dump({"textures":{"p":"wozorfoz:item/spot_sol/platine","particle":"wozorfoz:item/spot_sol/platine"},"display":fixe,
  "elements":[{"from":[1,0,1],"to":[15,.8,15],"faces":{"up":{"uv":[0,0,16,16],"texture":"#p"},**{f:cote for f in("north","south","east","west")}}}]},open(f"{M}/platine.json","w"))
c=10.6/32*14                                        # rayon de la lentille en pixels de modèle
json.dump({"textures":{"l":"wozorfoz:item/spot_sol/lentille","particle":"wozorfoz:item/spot_sol/lentille"},"display":fixe,
  "elements":[{"from":[round(8-c,3),1,round(8-c,3)],"to":[round(8+c,3),1,round(8+c,3)],"shade":False,"faces":{"up":{"uv":[0,0,16,16],"texture":"#l","tintindex":0}}}]},open(f"{M}/lentille.json","w"))
json.dump({"model":{"type":"minecraft:model","model":"wozorfoz:item/spot_sol/platine"}},open(f"{A}/items/spot_sol.json","w"),indent=1)
json.dump({"model":{"type":"minecraft:model","model":"wozorfoz:item/spot_sol/lentille","tints":[{"type":"minecraft:dye","default":0xFFFFFF}]}},open(f"{A}/items/spot_sol_lentille.json","w"),indent=1)
