"""Chorégraphie de l'hymne officiel. Tempo variable : une grille par partie, mesurée sur le morceau.
Cérémonie : mouvements longs, or, rouge et blanc, ni stroboscope ni laser. Flammes et CO2 réservés à l'apothéose."""
import json
ev=[]
def at(t,*c):
    for x in c: ev.append((max(0,round(t*20)*50),x))
def grille(t0,p): return lambda m,b=0: t0+(m*4+b)*p
A=grille(7.476,.8889)   # thème, 67,5 à la noire : 8 mesures
B=grille(39.09,.8004)   # veille, 75 : 8 mesures
D=grille(67.69,.75)     # les années, 80 : 8 mesures
E=grille(103.73,.8576)  # apothéose, 70 : 6 mesures, dernier accord à E(6)
AV="lyres_av"; LEDS=("leds","led_dj_bas","led_dj_haut"); TOUT=("lyres","lyresbis",AV,"pars",*LEDS)
allumer=lambda t,col,*c: at(t,*[f"lumiere allumer {x} {col}" for x in c])
couleur=lambda t,col,*c: at(t,*[f"lumiere couleur {x} {col}" for x in c])
eteindre=lambda t,*c: at(t,*[f"lumiere eteindre {x}" for x in c])
stop=lambda t,*c: at(t,*[f"lumiere stop {x}" for x in c])
viser=lambda t,g,pan,inc,s: at(t,f"lumiere viser {g} {pan} {inc} {int(s*20)}")
bal=lambda t,g,a,b,s,inc: at(t,f"lumiere balayage {g} {a} {b} {int(s*20)} 0 {inc} miroir")
def niv(t,s,washs,fosse,dec): at(t,f"eclairage niveau washs {washs} {int(s*20)}",f"eclairage niveau fosse {fosse} {int(s*20)}",f"eclairage niveau decoupes {dec} {int(s*20)}")
def ecr(t,n,mode="boucle",cotes=None): at(t,f"ecran afficher centre {n}-c {mode}",f"ecran afficher cote_g {cotes or n}-s {mode}",f"ecran afficher cote_d {cotes or n}-s {mode}")
fumee=lambda t,c,s: at(t,f"pyro fumee fumees {int(s*20)} {c}")

# ---- 0:00 la nuit : pas de remise à noir brutale, on peut arriver du morceau précédent
at(0,"laser eteindre tout","lumiere stop tout","public distribuer","public eteindre"); eteindre(0,"pars",*LEDS,"booth","wozorfoz")
viser(0,"lyres",0,-85,2); viser(0,"lyresbis",0,-85,2); viser(0,AV,0,20,2); niv(0,2,0,0,0); ecr(0,"hymne-aube","unefois")
eteindre(2.2,"lyres","lyresbis",AV)
# ---- 0:04,8 premier accord : l'horizon s'allume
allumer(4.75,"orange","led_dj_bas","wozorfoz"); at(4.75,"lumiere stop wozorfoz","lumiere remplir wozorfoz 7","lumiere remplir led_dj_bas 4"); niv(4.75,2.6,4,1,3); fumee(4.75,"orange",4)
# ---- 0:07,5 thème : le soleil se lève, les lyres avant montent avec lui
t=A(0); allumer(t,"orange",AV,"booth"); viser(t,AV,0,80,10.4); niv(t,8,8,3,8); at(t,"public scintille or")
allumer(A(1),"rouge","lyres"); viser(A(1),"lyres",0,-40,7)
allumer(A(2),"rouge","leds"); at(A(2),"lumiere remplir leds 6")
# ---- 0:18 l'orchestre entier : le drapeau
t=A(3); ecr(t,"hymne-drapeau"); allumer(t,"jaune","lyresbis","led_dj_haut"); allumer(t,"rouge","pars"); niv(t,.5,12,5,10); at(t,"eclairage flash blinders 6 11 24","public vague rouge or 36")
at(t,f"lumiere eventail {AV} 45 55 30"); bal(t,"lyres",-30,30,3.55,-35); at(t,"lumiere eventail lyresbis 35 -30 30")
for m,(c1,c2,ev_av,ev_bis) in enumerate((("orange","jaune","20 75 60","15 -60 60"),("rouge","orange","55 40 60","40 -30 60"),("orange","blanc","25 75 60","15 -65 60"),("rouge","jaune","60 45 60","45 -25 60")),4):
    t=A(m); couleur(t,c1,"lyres","leds"); couleur(t,c2,AV); at(t,f"lumiere eventail {AV} {ev_av}",f"lumiere eventail lyresbis {ev_bis}")
    if m in(4,6): at(t,"eclairage flash blinders 5 9 24")
at(A(6),"public alterner rouge or 36")
# ---- 0:36 silence : tout s'éteint, l'engrenage reste au trait
t=A(8); stop(t,*TOUT); eteindre(t,"lyres","lyresbis","pars","leds","led_dj_haut"); niv(t,1.2,0,0,2); at(t,"public scintille or"); viser(t,AV,0,88,2.8); couleur(t,"orange",AV)
ecr(t,"hymne-veille")
# ---- 0:39 la veille : presque rien, un faisceau qui passe de lyre en lyre
t=B(0); at(t,f"lumiere chenillard {AV} 32 2 centre","lumiere couleur led_dj_bas orange","lumiere chenillard led_dj_bas 32 3 centre"); niv(t,6,3,2,6); fumee(t,"orange",12)
t=B(2); allumer(t,"rouge","lyresbis"); viser(t,"lyresbis",0,-85,0); bal(t+.1,"lyresbis",-10,10,6.4,-80)
t=B(4); stop(t,AV,"lyresbis"); couleur(t,"jaune",AV); at(t,f"lumiere chenillard {AV} 16 2 bords"); bal(t,"lyresbis",-22,22,6.4,-65); niv(t,6,5,2,8); at(t,"public vague or orange 32")
allumer(B(6),"orange","leds"); at(B(6),"lumiere chenillard leds 16 3 centre")
# ---- 1:04,7 montée
t=B(8); stop(t,AV,"lyresbis","led_dj_bas","leds"); couleur(t,"orange","leds","led_dj_bas"); viser(t,AV,0,15,2.9); viser(t,"lyresbis",0,-85,2.9); niv(t,2.8,9,4,8); fumee(t,"orange",3)
# ---- 1:07,7 les années : une image, une couleur et un geste par année
C1=["orange","rouge","jaune","rouge","orange","rouge","jaune","orange","rouge","blanc"]
for i in range(10):
    t=D(i) if i<6 else D(6+(i-6)//2,2*((i-6)%2)); c=C1[i]; n=5+i*.75  # les années et la devise doivent se lire : aucun faisceau devant l'écran central
    if i==0: ecr(t,"hymne-annees","unefois"); allumer(t,"rouge","led_dj_haut"); eteindre(t,"lyresbis"); at(t,"public vague orange or 30")
    couleur(t,c,AV,"leds","led_dj_haut")
    at(t,f"lumiere eventail {AV} {15+i*5} {80-i*4} {30 if i<6 else 20}",f"lumiere flash led_dj_bas 6")
    niv(t,1.4,round(n),2+i//3,6+i//3)
    if i==3: allumer(t,"rouge","pars")
    if i==6: allumer(t,"rouge","lyres"); at(t,"lumiere eventail lyres 60 -15 20"); at(t,"public alterner rouge or 30")
    if i in(0,6): at(t,"eclairage flash blinders 5 9 20")
    if i==9: at(t,"public couleur or","eclairage flash blinders 6 11 24")
# ---- 1:32 recueillement, puis la devise mot à mot
t=D(8); stop(t,*TOUT); eteindre(t,"lyres","lyresbis","pars","leds","led_dj_haut"); couleur(t,"rouge",AV,"led_dj_bas","wozorfoz"); viser(t,AV,0,88,4); niv(t,3,1,1,3); ecr(t,"hymne-devise","unefois"); at(t,"public scintille rouge"); fumee(t,"rouge",8)
t0=D(8)
couleur(t0+5.95,"orange",AV,"wozorfoz","led_dj_bas"); niv(t0+5.95,2,4,2,5)
allumer(t0+8.05,"orange","leds","led_dj_haut"); at(t0+8.05,"lumiere remplir leds 3"); couleur(t0+8.05,"jaune",AV,"wozorfoz"); niv(t0+8.05,1.8,7,3,7)
t=t0+9.9; couleur(t,"blanc",AV,"wozorfoz"); at(t,f"lumiere eventail {AV} 60 60 40"); allumer(t,"rouge","pars"); niv(t,2,10,4,8); at(t,"public couleur blanc")
# ---- 1:43,7 apothéose
for m in range(6):
    t=E(m); c1,c2=(("rouge","jaune"),("orange","blanc"),("rouge","orange"),("jaune","rouge"),("rouge","blanc"),("orange","jaune"))[m]
    if m==0:
        ecr(t,"hymne-gloire",cotes="hymne-drapeau"); allumer(t,"rouge","pars","lyres"); allumer(t,"jaune","led_dj_haut","lyresbis"); niv(t,.5,11,5,10); bal(t,"lyres",-40,40,3.43,-30); at(t,"public vague rouge or 34","eclairage flash blinders 6 12 24","lumiere chenillard led_dj_bas 17 4 centre")
    couleur(t,c1,"lyres","leds","booth"); couleur(t,c2,AV,"lyresbis","wozorfoz")
    a=m%2==0; at(t,f"lumiere eventail {AV} {60 if a else 25} {40 if a else 75} 50",f"lumiere eventail lyresbis {45 if a else 15} {-25 if a else -65} 50")
    if m==2: at(t,"pyro flamme flammes 20 5","eclairage flash blinders 6 13 24","public alterner rouge or 34"); niv(t,.5,13,6,10); stop(t,"lyres"); bal(t,"lyres",-40,40,1.72,-25)
    if m>2: at(t,f"pyro flamme flammes 16 {4+m//2}","eclairage flash blinders 5 11 20")
    if m==4: at(t,"public vague rouge or 17","pyro etincelles flammes 60 5")
# ---- 2:04,3 dernier accord, tenu jusqu'à 2:05,8
t=E(6); stop(t,*TOUT); allumer(t,"blanc",*TOUT,"booth","wozorfoz"); ecr(t,"hymne-fin"); at(t,f"lumiere eventail {AV} 60 45 20","lumiere eventail lyres 50 -20 20","lumiere eventail lyresbis 30 -30 20","pyro flamme flammes 28 8","pyro co2 co2 28 8","pyro etincelles flammes 60 6","eclairage flash blinders 8 15 30","public couleur or"); niv(t,.2,14,6,11)
# ---- la salle retombe, le drapeau reste
t=126.1; couleur(t,"orange",AV,"wozorfoz","led_dj_bas"); eteindre(t,"lyres","lyresbis","pars","leds","led_dj_haut"); viser(t,AV,0,88,4); niv(t,4,3,2,6); at(t,"public scintille or")
eteindre(130.6,AV,"booth","led_dj_bas"); niv(130.6,2,0,1,2)
eteindre(133,"wozorfoz"); at(133,"public eteindre","eclairage noir 20","ecran noir centre","ecran noir cote_g","ecran noir cote_d")

ev.sort(key=lambda x:x[0]); fmt=lambda ms:f"{ms//60000}:{(ms//1000)%60:02d}.{(ms%1000)//10:02d}"; q=lambda c:json.dumps(c,ensure_ascii=False)
L=["# « Pour que vive l'Empire », hymne officiel (instrumentale) — chorégraphie de cérémonie, tempo variable",
"# nuit 0:00 · lever 0:04 · thème 0:07 · drapeau 0:18 · silence 0:36 · veille 0:39 · les années 1:07 · devise 1:31 · apothéose 1:43 · dernier accord 2:04",
'morceau: "hymne"','enceinte: "scenemain"','piste: "local://hymne.mp3"','enchainer: "2:12.00"','fondu: 1','offset: 0','duree: "2:14.00"','actions:']
i=0
while i<len(ev):
    t=ev[i][0]; g=[]
    while i<len(ev) and ev[i][0]==t: g.append(ev[i][1]); i+=1
    L+=[f'  - t: "{fmt(t)}"']+([f'    commande: {q(g[0])}'] if len(g)==1 else ['    commandes:']+[f'      - {q(c)}' for c in g])
open('hymne.yml','w').write("\n".join(L)+"\n"); print(len(ev),"commandes")
