import sys; sys.path.insert(0,'/home/claude')
exec(open('/home/claude/apercu_v2.py').read().split("vues=")[0])
import wendigo_v2 as w2
pc=tx['peau_cendre'].astype(float)
def givre(force):
    a=pc.copy(); h=a.shape[0]
    y=np.arange(h)[:,None]/h
    t=(0.25+0.75*y)*force
    ice=np.array([196,222,236.])
    a[...,:3]=a[...,:3]*(1-t[...,None])+ice*t[...,None]
    r=np.random.default_rng(3).random(a.shape[:2])<0.12*force
    a[r,:3]=(235,245,252)
    return np.clip(a,0,255).astype(np.uint8)
tx['givre']=givre(0.75); tx['givre_doux']=givre(0.3)
ps=pc.copy(); r=np.random.default_rng(5)
for _ in range(7):
    cx,cy,rr=r.uniform(0,32),r.uniform(0,32),r.uniform(3,7)
    yy,xx=np.mgrid[0:32,0:32]; m=(xx-cx)**2+(yy-cy)**2<rr**2*(0.6+0.6*r.random((32,32)))
    ps[m,:3]=ps[m,:3]*0.35+np.array([80,12,10])*0.65
tx['peau_sang']=ps.astype(np.uint8)
pl=uni((110,22,20),s=0.25); pl[::3,:,:3]=(60,8,8); tx['plaie']=pl
bg=np.array(Image.open('/home/claude/wozorfoz-resourcepack/pack/assets/wozorfoz/textures/item/nature/wendigo_bois_sombre.png').convert('RGBA')).astype(float)
bg[...,:3]=bg[...,:3]*0.55+np.array([205,225,238])*0.45; tx['bois_givre']=bg.astype(np.uint8)
tx['fourrure']=np.array(Image.open('/home/claude/wozorfoz-resourcepack/pack/assets/wozorfoz/textures/item/nature/fourrure_brun.png').convert('RGBA').crop((0,0,16,16)))
tx['sol']=uni((54,48,42))
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',20)
S=330; noms=list(w2.FINITIONS)
W=Image.new('RGB',(S*3,(S+30)*3),(24,22,26)); d=ImageDraw.Draw(W)
for r_,n in enumerate(noms):
    t2=dict(tx); 
    for k,v in w2.TEX_FINITIONS[n].items(): t2[k]=tx[v]
    parts=w2.construire(w2.FINITIONS[n]); els=[e for v in parts.values() for e in v]
    els.append({"from":[-8,-0.01,-4],"to":[28,0,20],"faces":{"up":{"texture":"#sol","uv":[0,0,16,16]}}})
    M={"textures":{k:k for k in t2},"elements":els}
    for c,(yaw,pitch,zoom,cen) in enumerate(((20,8,1.25,(11,13,8)),(-160,8,1.25,(11,13,8)),(35,8,3.2,(14,17,8)))):
        W.paste(render(M,t2,size=S,yaw=yaw,pitch=pitch,zoom=zoom,center=cen,bg=(24,22,26)),(c*S,r_*(S+30)+30))
    d.text((10,r_*(S+30)+5),n,fill=(232,222,200),font=f)
W.save('/home/claude/apercu_finitions.png')
