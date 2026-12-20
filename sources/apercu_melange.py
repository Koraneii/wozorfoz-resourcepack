import sys; sys.path.insert(0,'/home/claude')
exec(open('/home/claude/apercu_finitions.py').read().split("f=ImageFont")[0])
import json, copy
# givre + sang sur les extrémités
gs=tx['givre'].astype(float); r=np.random.default_rng(9)
for _ in range(6):
    cx,cy,rr=r.uniform(0,32),r.uniform(8,32),r.uniform(3,6)
    yy,xx=np.mgrid[0:32,0:32]; m=(xx-cx)**2+(yy-cy)**2<rr**2*(0.6+0.6*r.random((32,32)))
    gs[m,:3]=gs[m,:3]*0.3+np.array([78,10,10])*0.7
# givre dominant, sang seulement au bout (bas de la texture)
gs=tx['givre'].astype(float); hh=np.arange(32)[:,None]
bout=np.broadcast_to(hh>=26,(32,32)) & (np.random.default_rng(4).random((32,32))<0.75)
gs[bout,:3]=gs[bout,:3]*0.3+np.array([84,12,12])*0.7
tx['givre_sang']=gs.astype(np.uint8)
gr=np.array(Image.open('/home/claude/wozorfoz-resourcepack/pack/assets/wozorfoz/textures/item/nature/wendigo_griffe.png').convert('RGBA')).astype(float)
gr[...,:3]=gr[...,:3]*0.5+np.array([90,14,12])*0.5; tx['griffe_sang']=gr.astype(np.uint8)
pc0=tx['peau_cendre'].astype(float)
pt=pc0.copy(); pt[...,:3]=pt[...,:3]*0.75+np.array([206,200,186])*0.25; tx['peau_tendue']=np.clip(pt,0,255).astype(np.uint8)
pcr=pc0.copy(); pcr[...,:3]*=0.62; tx['peau_creuse']=pcr.astype(np.uint8)
# peau tendue sur les côtes : la peau cendre, des sillons d'ombre entre les côtes
pc=tx['peau_cendre'].astype(float); y=np.arange(32)[:,None]
sill=((y%5)==0)|((y%5)==1)
pc[np.broadcast_to(sill,(32,32)),:3]*=0.62
pc[np.broadcast_to((y%5)==3,(32,32)),:3]*=1.12
tx['peau_cotes']=np.clip(pc,0,255).astype(np.uint8)
tx['sol']=uni((54,48,42))
# ancien wendigo (v1) pour comparaison
v1=json.load(open('/home/claude/wozorfoz-resourcepack/pack/assets/wozorfoz/models/item/nature/wendigo.json'))
A='/home/claude/wozorfoz-resourcepack/pack/assets/'
for k,v in v1['textures'].items():
    ns,p=v.split(':'); im=Image.open(f"{A}{ns}/textures/{p}.png").convert('RGBA'); w,h=im.size
    if h>w: im=im.crop((0,0,w,w))
    tx[v.split('/')[-1]]=np.array(im)
t2=dict(tx)
for k,v in w2.TEX_MELANGE.items(): t2[k]=tx[v]
t2['griffe']=tx['griffe_sang']
bg2=np.array(Image.open('/home/claude/wozorfoz-resourcepack/pack/assets/wozorfoz/textures/item/nature/wendigo_bois_sombre.png').convert('RGBA')).astype(float)
bg2[...,:3]=bg2[...,:3]*0.85+np.array([205,225,238])*0.15
pts=np.random.default_rng(11).random(bg2.shape[:2])<0.06
bg2[pts,:3]=(222,236,246)
t2['bois_givre']=np.clip(bg2,0,255).astype(np.uint8)
parts=w2.construire(w2.MELANGE); els=[e for v in parts.values() for e in v]
sol={"from":[-8,-0.01,-4],"to":[28,0,20],"faces":{"up":{"texture":"#sol","uv":[0,0,16,16]}}}
M={"textures":{k:k for k in t2},"elements":els+[sol]}
M1={"textures":dict(v1['textures'],sol='sol'),"elements":v1['elements']+[sol]}
S=360
W=Image.new('RGB',(S*4,S+30),(24,22,26)); d=ImageDraw.Draw(W); f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
W.paste(render(M1,t2,size=S,yaw=20,pitch=8,zoom=1.25,center=(11,12,8),bg=(24,22,26)),(0,30)); d.text((10,6),"actuel (v1)",fill=(200,190,170),font=f)
for i,(yaw,pitch,zoom,cen,lab) in enumerate(((20,8,1.25,(11,13,8),"givre + charogne"),(90,4,1.25,(11,13,8),"de face"),(-160,8,1.25,(11,13,8),"de dos")),1):
    W.paste(render(M,t2,size=S,yaw=yaw,pitch=pitch,zoom=zoom,center=cen,bg=(24,22,26)),(i*S,30)); d.text((i*S+10,6),lab,fill=(232,222,200),font=f)
W.save('/home/claude/apercu_melange.png')
