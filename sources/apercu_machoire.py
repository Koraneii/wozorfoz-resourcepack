import sys; sys.path.insert(0,'/home/claude')
exec(open('/home/claude/apercu_poses_v2.py').read().split("f=ImageFont")[0])
import poses_wendigo as pw
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
noms=sys.argv[1:] or ["repos","repas","morsure","bond","course_a"]
S=320; W=Image.new('RGB',(S*len(noms),S),(30,28,34)); dr=ImageDraw.Draw(W)
for i,n in enumerate(noms):
    q=pw.ajuster(POSES[n],parts,wo.poser); Wm,_=wo.poser(q,parts)
    # centre sur la tête
    c=(Wm['tete'][:3,:3]@np.array(w2.PIVOTS['tete'])+Wm['tete'][:3,3])+np.array([3,0,0])
    W.paste(render(scene(POSES[n]),tx,size=S,yaw=25,pitch=8,zoom=3.2,center=tuple(c),bg=(30,28,34)),(i*S,0))
    dr.text((i*S+8,6),n,fill=(230,220,200),font=f)
W.save('/home/claude/apercu_machoire.png')
