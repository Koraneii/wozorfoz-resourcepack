import re, json
src=open('constitution.md').read()
src=src.replace('\\!','!').replace('\u00a0',' ')
lines=[l.strip() for l in src.split('\n')]
# blocs : ('titre', txt) / ('art', label, txt) / ('al', txt)
blocs=[]
for l in lines:
    if not l or l=='#': continue
    t=re.sub(r'^#+\s*','',l).replace('***','').replace('**','').strip()
    if not t: continue
    if t.upper().startswith('CONSTITUTION IMP'): continue
    m=re.match(r'^Titre\s+([IVX]+)\s*-\s*(.*)$',t)
    if m: blocs.append(('titre','Titre '+m.group(1),m.group(2).strip())); continue
    m=re.match(r'^(Article\s+[\d-]+\.)\s*-?\s*(.*)$',t)
    if m: blocs.append(('art',m.group(1),m.group(2).strip())); continue
    blocs.append(('al','',t))
W={'i':2,'l':3,'t':4,' ':4,'I':4,'.':2,',':2,"'":2,'’':2,'!':2,':':2,';':2,'f':5,'k':5,'«':6,'»':6,'(':4,')':4,'[':4,']':4,'"':4,'*':4,'<':5,'>':5}
def larg(s,bold=False): return sum(W.get(c,6)+(1 if bold else 0) for c in s)
LMAX=113; NL=14
def morceaux(txt):
    # coupe les alinéas « - » en lignes séparées
    parts=re.split(r'(?<=[.;:»!,])\s+-\s+',txt)
    return [p.strip(' -') for p in parts if p.strip(' -')]
# mise en page : liste de pages, chaque page = liste de lignes, ligne = liste de segments (texte, style)
pages=[];page=[]
def nouvelle_page():
    global page
    if page: pages.append(page)
    page=[]
def ajouter_ligne(segs):
    global page
    if len(page)>=NL: nouvelle_page()
    page.append(segs)
def couler(segments):
    """segments: [(texte, style)] ; coupe aux mots."""
    ligne=[];w=0
    mots=[]
    for txt,st in segments:
        for i,m in enumerate(re.split(r'(?<!«)(\s+)(?![»!?:;])',txt)):
            if m: mots.append((m,st))
    for m,st in mots:
        b=st.get('bold',False)
        if m.isspace():
            if not ligne: continue
            m=' '
        mw=larg(m,b)
        if w+mw>LMAX and not m.isspace():
            # retire l'espace final
            if ligne and ligne[-1][0]==' ': ligne.pop()
            ajouter_ligne(ligne); ligne=[];w=0
        if m==' ' and not ligne: continue
        ligne.append((m,st)); w+=mw
    if ligne: ajouter_ligne(ligne)
OR={'color':'#8a5a00'}; ROUGE={'color':'#7a1010'}
# page de garde
V={}
def P(*ls): return [list(l) if l else [('',{})] for l in ls]
pages.append(P(None,None,[('  CONSTITUTION',{'bold':True,'color':'#7a1010'})],[('     IMPÉRIALE',{'bold':True,'color':'#7a1010'})],None,
 [('  Empire Consulaire',{'italic':True,'color':'#8a5a00'})],[('     de Wôzorfôz',{'italic':True,'color':'#8a5a00'})],None,
 [('« Nous le rendons fort,',{'italic':True})],[('  il nous rend fiers.',{'italic':True})],[('   Que l\'Empire',{'italic':True})],[('   prospère ! »',{'italic':True})],None,
 [('Version 4.1 en vigueur',{'color':'dark_gray'})]))
for b in blocs:
    if b[0]=='titre':
        nouvelle_page()
        couler([(b[1],{'bold':True,'color':'#7a1010'})])
        couler([(b[2],{'bold':True,'color':'#8a5a00'})])
        ajouter_ligne([('',{})])
    elif b[0]=='art':
        if len(page)>=NL-2: nouvelle_page()
        ms=morceaux(b[2])
        couler([(b[1]+' ',{'bold':True}),('— '+(ms[0] if ms else ''),{})])
        for m in ms[1:]: couler([('– '+m,{})])
        if len(page)<NL: ajouter_ligne([('',{})])
    else:
        for m in morceaux(b[2]): couler([(m,{})])
        if len(page)<NL: ajouter_ligne([('',{})])
nouvelle_page()
# dernière page
pages.append(P(None,None,None,[('  Fait sous le sceau',{'italic':True})],[('  de la Charge',{'italic':True})],[('  Consulaire.',{'italic':True})],None,None,[('   Vive l\'Empire !',{'bold':True,'color':'#7a1010'})]))
# nettoie lignes vides en fin de page
def snbt_str(s): return '"'+s.replace('\\','\\\\').replace('"','\\"').replace('\n','\\n')+'"'
def comp(segs):
    out=[]
    for t,st in segs:
        d=['text:'+snbt_str(t)]
        for k,v in st.items():
            d.append(f'{k}:'+('true' if v is True else snbt_str(v)))
        out.append('{'+','.join(d)+'}')
    return out
pgs=[]
for p in pages:
    while p and all(t.strip()=='' for t,_ in p[-1]) : p=p[:-1]
    assert len(p)<=14,len(p)
    segs=[]
    for i,l in enumerate(p):
        # fusionne segments contigus de même style
        for t,st in l: segs.append((t,st))
        if i<len(p)-1: segs.append(('\n',{}))
    m=[]
    for t,st in segs:
        if m and m[-1][1]==st: m[-1]=(m[-1][0]+t,st)
        else: m.append((t,st))
    pgs.append('[{text:""},'+','.join(comp(m))+']')
print(len(pages),'pages')
cmd='give @s written_book[written_book_content={title:"Constitution Impériale",author:"Empire de Wôzorfôz",generation:0,resolved:true,pages:['+','.join(pgs)+']},item_name={text:"Constitution Impériale",color:"gold",italic:false},rarity="epic"] 1'
open('livre_constitution.mcfunction','w').write('# Livre de la Constitution Impériale (V4.1 en vigueur) pour le serment, à poser sur le lutrin\n'+cmd+'\n')
print(len(cmd))
# aperçu texte
for i,p in enumerate(pages[:6]+pages[-3:]):
    print('--- page',i); print('\n'.join(''.join(t for t,_ in l) for l in p))
