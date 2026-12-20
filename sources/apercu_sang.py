import sys; sys.path.insert(0,'/home/claude')
exec(open('/home/claude/apercu_detail.py').read().split("S=400")[0])
P=np.array([e['from'] for e in parts['main_g']]+[e['to'] for e in parts['main_g']])
c=tuple(P.mean(0)); print(c)
S=400
W=Image.new('RGB',(S*3,S),(24,22,26))
for i,(yaw,pitch,zoom,cen) in enumerate(((35,12,4.2,(15.5,16.5,8)),(20,10,5,c),(-60,10,5,c))):
    W.paste(render(M,tx,size=S,yaw=yaw,pitch=pitch,zoom=zoom,center=cen,bg=(24,22,26)),(i*S,0))
W.save('/home/claude/apercu_sang.png')
