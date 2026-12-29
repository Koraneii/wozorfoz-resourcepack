import json,base64
g={tuple(map(int,k.split(','))):b for k,b in json.load(open('blocs.json')).items()}
mi=[min(k[i] for k in g) for i in range(3)]; ma=[max(k[i] for k in g) for i in range(3)]; W,H,L=[b-a+1 for a,b in zip(mi,ma)]
idx={'air':0}; seq=[]
for y in range(H):
    for z in range(L):
        for x in range(W):
            b=g.get((x+mi[0],y+mi[1],z+mi[2]),'air')
            seq.append(idx.setdefault(b,len(idx)))
pal=list(idx); o=bytearray(); i=0
while i<len(seq):
    j=i
    while j<len(seq) and seq[j]==seq[i] and j-i<65535: j+=1
    o+=bytes((seq[i]&255,seq[i]>>8,(j-i)&255,(j-i)>>8)); i=j
D=json.dumps(dict(dim=[W,H,L],o=mi,pal=pal,d=base64.b64encode(bytes(o)).decode()),separators=(',',':'))
open('index.html','w').write(open('modele.html').read().replace('/*DATA*/',D)); print(len(D))
