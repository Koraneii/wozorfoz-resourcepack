import sys; sys.path.insert(0,'/home/claude')
import numpy as np, json
from PIL import Image, ImageDraw, ImageFont
import wendigo_v2 as w2, modeles_grotte as mg
from render_mc import render
A='/home/claude/wozorfoz-resourcepack/pack/assets/wozorfoz/textures/item/nature/'
tx={n:np.array(Image.open(A+'wendigo_'+n+'.png').convert('RGBA')) for n in ['peau_cendre','cotes','crane','bois_sombre','poils','griffe','os_sale']}
mg.generer_textures()
def uni(c,n=16,s=0.08,g=1):
    r=np.random.default_rng(g); a=np.zeros((n,n,4),np.uint8); a[...,:3]=np.clip(np.array(c)[None,None]*(1+s*r.normal(0,1,(n,n)))[...,None],0,255); a[...,3]=255; return a
man=mg.tissu(32,77,(58,44,34)); tx['manteau']=man
ce=np.zeros((16,16,4),np.uint8); y,x=np.mgrid[0:16,0:16]
cols=[(150,24,24),(30,50,110),(200,160,40),(30,90,50)]
for i in range(16):
    for j in range(16): ce[i,j,:3]=cols[((j+abs(i-8))//2)%4]
ce[...,3]=255; tx['ceinture']=ce
tx['orbite']=uni((10,8,8)); tx['oeil']=uni((230,30,20),s=0.02); tx['dent']=uni((214,196,140)); tx['sang']=uni((86,10,10),s=0.2)
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',20)
vues=[("3/4",20,8),("profil",0,4),("face",90,4)]
noms=list(w2.VARIANTES)
S=330
W=Image.new('RGB',(S*3,(S+30)*len(noms)),(24,22,26)); d=ImageDraw.Draw(W)
for r,n in enumerate(noms):
    parts=w2.construire(w2.VARIANTES[n])
    els=[e for v in parts.values() for e in v]
    els.append({"from":[-8,-0.01,-4],"to":[28,0,20],"faces":{"up":{"texture":"#sol","uv":[0,0,16,16]}}})
    tx['sol']=uni((54,48,42))
    M={"textures":{k:k for k in tx},"elements":els}
    for c,(vn,yaw,pitch) in enumerate(vues):
        im=render(M,tx,size=S,yaw=yaw,pitch=pitch,zoom=1.25,center=(11,13,8),bg=(24,22,26))
        W.paste(im,(c*S,r*(S+30)+30))
    d.text((10,r*(S+30)+5),n,fill=(232,222,200),font=f)
W.save('/home/claude/apercu_v2.png')
print([sum(len(v) for v in w2.construire(p).values()) for p in w2.VARIANTES.values()])
