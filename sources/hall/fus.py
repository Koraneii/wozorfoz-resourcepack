import json
a=json.load(open('blocs.json')); b=json.load(open('parvis.json')); assert not set(a)&set(b); json.dump({**a,**{k:v for k,v in b.items() if not v.startswith('dirt')}},open('tout.json','w'))
