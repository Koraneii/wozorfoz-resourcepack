"""Chorégraphie de « DEMON'S SHOT » : grille fixe à 126 BPM, mesure 0 à 2,195 s."""
import json
P=60/126; T0=2.195; DUR=261.59
B=lambda m,b=0: T0+(m*4+b)*P
ev=[]
def at(t,*c):
    for x in c: ev.append((max(0,round(t*20)*50),x))
SUSP=["lyres","lyresbis"]; AV="lyres_av"; TOUT=[*SUSP,AV,"pars","leds","led_dj_bas","led_dj_haut"]
allumer=lambda t,col,*c: at(t,*[f"lumiere allumer {x} {col}" for x in c])
stop=lambda t,*c: at(t,*[f"lumiere stop {x}" for x in c])
eteindre=lambda t,*c: at(t,*[f"lumiere eteindre {x}" for x in c])
def ecr(t,n,mode="boucle"): at(t,f"ecran afficher centre {n}-c {mode}",f"ecran afficher cote_g {n}-s {mode}",f"ecran afficher cote_d {n}-s {mode}")
fumee=lambda t,c,s: at(t,f"pyro fumee fumees {int(s*20)} {c}")
T1,T2=9.524,4.762        # un temps, un demi-temps en ticks : WzLumieres 1.7.0 accepte les décimales
# public et balayages restent en ticks entiers : multiples de 19 (2 temps = 19,05)

def silence(m,col="rose"):
    """La mesure sans musique avant chaque refrain : tout s'éteint, deux yeux s'ouvrent."""
    t=B(m); stop(t,*TOUT); eteindre(t,*TOUT,"booth"); ecr(t,"demon-regard","unefois")
    at(t,"public eteindre","eclairage niveau tout 0 0")

def couplet(m0,m1,c1,c2):
    t=B(m0); stop(t,*TOUT); allumer(t,c1,"lyres","leds","led_dj_haut","booth"); allumer(t,c2,"lyresbis","led_dj_bas",AV)
    at(t,"lumiere balayage lyres -35 35 19 1 -25 miroir","lumiere balayage lyresbis -25 25 38 2 -40",
       f"lumiere eventail {AV} 25 60 10",f"lumiere alterner leds {c1} {c2} {T1}",f"lumiere chenillard led_dj_bas {T2} 3",
       *([f"lumiere chenillard lyres {T1} 3 arriere"] if m0>8 else []),
       "eclairage niveau washs 8 10","eclairage niveau fosse 4 20",f"public alterner {c1} {c2} 19")
    for m in range(m0,m1):
        t=B(m); k=m-m0
        if k%8==0: ecr(t,"demon-couplet")
        at(t,"eclairage flash blinders 3 14 7" if k%2==0 else "lumiere flash leds 3")
        if k%8==4: at(t,f"lumiere couleur {AV} {c1}",f"lumiere eventail {AV} 45 40 19",f"lumiere chenillard {AV} {T2} 2 {'centre' if k%16==4 else 'bords'}",f"lumiere couleur lyres {c2}","lumiere allumer pars "+c1)
        if k and k%8==0: stop(t,AV); at(t,f"lumiere couleur {AV} {c2}",f"lumiere balayage {AV} -30 30 38 0 55 miroir",f"lumiere couleur lyres {c1}",f"public vague {c1} {c2} 38","lumiere eteindre pars")

def pre(m0,m1):
    """Basse à contretemps : la salle se resserre, violet et cyan."""
    t=B(m0); stop(t,*TOUT); eteindre(t,"pars","leds","led_dj_haut"); allumer(t,"violet","lyres","booth"); allumer(t,"cyan","lyresbis",AV,"led_dj_bas")
    ecr(t,"demon-pre"); fumee(t,"violet",(m1-m0)*4*P)
    at(t,"lumiere balayage lyres -20 20 38 2 -65","lumiere viser lyresbis 0 -80 30",f"lumiere chenillard lyresbis {T1} 2 arriere",f"lumiere viser {AV} 0 70 20",f"lumiere chenillard {AV} {T1} 2 rebond",f"lumiere chenillard led_dj_bas {T2} 2",
       "eclairage niveau washs 3 30","eclairage niveau fosse 2 30","eclairage niveau decoupes 9 20","public scintille cyan")
    at(B(m0+4),f"lumiere chenillard {AV} {T2} 2 centre","lumiere balayage lyresbis -30 30 19 1 -50","public vague violet cyan 38","lumiere allumer leds violet",f"lumiere chenillard leds {T2} 4")

def montee(m0):
    """Trois mesures : deux de montée, une de silence."""
    t=B(m0); ecr(t,"demon-montee","unefois"); stop(t,*TOUT)
    allumer(t,"blanc","lyres","lyresbis","led_dj_bas","led_dj_haut"); eteindre(t,"pars","leds",AV)
    at(t,f"lumiere viser {AV} 0 0 0","lumiere balayage lyres -30 30 10 2 -30","lumiere strobe lyresbis 5","lumiere chenillard led_dj_bas 2.381 4 centre","lumiere chenillard led_dj_haut 2.381 4 centre",
       "eclairage niveau washs 12 70","public vague violet blanc 19")
    t=B(m0+1); at(t,f"lumiere allumer {AV} rose",f"lumiere viser {AV} 0 85 34","lumiere strobe lyres 3","lumiere allumer pars rose","lumiere strobe pars 5","public vague rose blanc 10")
    silence(m0+2)

def refrain(m0,n,c1,c2,vis="demon-refrain",flammes=4):
    t=B(m0); stop(t,*TOUT); allumer(t,c1,*TOUT,"booth"); ecr(t,vis)
    at(t,f"lumiere couleur {AV} {c2}",f"lumiere couleur wozorfoz {c1}","lumiere flash tout 4","pyro flamme flammes 20 6","pyro co2 co2 20 7",
       "eclairage flash blinders 4 15 10","eclairage niveau washs 12 0","eclairage niveau fosse 6 0","eclairage niveau decoupes 4 0",
       "lumiere balayage lyres -45 45 10 0 -20 miroir","lumiere eventail lyresbis 40 -20 5",f"lumiere eventail {AV} 55 40 4",
       f"lumiere alterner leds {c1} {c2} {T1}","lumiere chenillard led_dj_bas 2.381 4 centre",f"lumiere arcenciel led_dj_haut {T2} 1",f"public vague {c1} {c2} 19","public flash 5")
    for k in range(1,n):
        t=B(m0+k)
        if k%8==0:
            stop(t,AV); ecr(t,vis); at(t,"pyro co2 co2 15 6","lumiere flash tout 3",f"lumiere couleur lyres {c1}",f"lumiere couleur {AV} {c2}",f"lumiere eventail {AV} 55 40 6",f"public vague {c1} {c2} 19")
        at(t,"eclairage flash blinders 3 15 7" if k%2==0 else "lumiere flash pars 3")
        if k%flammes==0: at(t,"pyro flamme flammes 12 5")
        if k%8==4: at(t,f"lumiere couleur lyres {c2}",f"lumiere couleur {AV} {c1}",f"lumiere balayage {AV} -40 40 19 0 50 miroir",f"lumiere chenillard {AV} {T2} 3 rebond","lumiere eventail lyresbis 20 -40 10",f"public alterner {c1} {c2} 19")
        if k%8==7: at(t,"lumiere strobe pars 4"); at(B(m0+k+1)-.05,"lumiere stop pars")

# ---- entrée : aucune remise à noir, pour s'enchaîner à la suite du morceau précédent
at(0,"laser eteindre tout","lumiere stop tout","lumiere eteindre pars","lumiere eteindre leds","lumiere eteindre led_dj_haut","lumiere viser lyres 0 -85 38",f"lumiere viser {AV} 0 85 38",
   "public distribuer","eclairage niveau washs 0 20","eclairage niveau fosse 2 30","eclairage niveau decoupes 5 30")
ecr(0,"demon-intro","unefois"); fumee(0,"rose",10)
at(B(0),"lumiere allumer lyres rose","lumiere allumer booth rose","lumiere couleur wozorfoz rose","lumiere remplir wozorfoz 9","public scintille rose")
at(B(2),f"lumiere allumer {AV} cyan",f"lumiere viser {AV} 0 75 20",f"lumiere chenillard {AV} {T1} 2 centre","lumiere couleur led_dj_bas cyan",f"lumiere chenillard led_dj_bas {T2} 2")
at(B(4),f"lumiere chenillard {AV} {T2} 2 centre","lumiere allumer lyresbis cyan","lumiere balayage lyresbis -25 25 38 2 -50","lumiere balayage lyres -25 25 38 2 -55","public vague rose cyan 38","lumiere allumer leds rose",f"lumiere chenillard leds {T2} 4")
ecr(B(4),"demon-pre")
at(B(6),"lumiere strobe lyresbis 5","lumiere chenillard leds 2.381 4 centre","public vague rose blanc 19","eclairage niveau washs 8 38")
silence(7)
at(B(8),"pyro co2 co2 20 7","lumiere flash tout 4")
couplet(8,31,"rose","cyan")
at(B(16),"pyro flamme flammes 10 5"); at(B(24),"pyro flamme flammes 10 5")
pre(31,37); montee(37)
refrain(40,16,"rose","cyan")
couplet(56,64,"magenta","bleu_clair")
# ---- cassure : 3 temps de vide, puis 8 mesures lourdes à demi-tempo
t=B(64); stop(t,*TOUT); eteindre(t,*TOUT,"booth","wozorfoz"); at(t,"ecran noir centre","ecran noir cote_g","ecran noir cote_d","eclairage niveau tout 0 0","public eteindre")
L=lambda m,b=0: B(64+m,3+b)
t=L(0); allumer(t,"vert",*SUSP,AV,"leds","led_dj_bas","booth","wozorfoz"); ecr(t,"demon-lourd")
at(t,"pyro flamme flammes 25 7","pyro co2 co2 25 8","lumiere flash tout 5","eclairage flash blinders 5 15 14","eclairage niveau fosse 5 0","public couleur vert",
   "lumiere viser lyres 0 -80 0",f"lumiere eventail {AV} 60 30 4","lumiere viser lyresbis 0 -10 6","lumiere arcenciel led_dj_haut 5 1"); fumee(t,"vert",8*4*P)
at(t,"laser allumer lasers vert","laser eventail lasers 80 24 6")
for k in range(1,8):
    t=L(k); a=k%2==0
    at(t,"eclairage flash blinders 4 15 12",f"lumiere couleur {AV} {'vert' if a else 'rose'}",f"lumiere eventail {AV} {60 if a else 15} {30 if a else 75} 5",
       f"lumiere eventail lyres {0 if a else 45} {-80 if a else -30} 5",f"public couleur {'vert' if a else 'rose'}","public flash 3")
    at(L(k,2),"lumiere flash leds 4","lumiere flash lyresbis 4")
    if k in(2,4,6): at(t,"pyro flamme flammes 10 6")
    # lasers : une figure toutes les 2 mesures, toujours au-dessus du DJ (24° et plus)
    if k==2: at(t,"laser vague lasers 80 8 38 28")
    if k==4: at(t,"laser tunnel lasers 26 57 34","laser couleur lasers rose")
    if k==6: at(t,"laser ciseaux lasers 80 38 26","laser couleur lasers vert","laser chenillard lasers 2.381 3")
    if k==4: ecr(t,"demon-lourd"); at(t,f"lumiere chenillard lyres {T2} 3 arriere")
    if k==6: at(t,f"lumiere chenillard {AV} {T2} 3 bords")
at(L(8),"laser eteindre lasers")
couplet(73,80,"rose","violet"); allumer(B(73),"rose","wozorfoz")
pre(80,86); montee(86)
refrain(89,16,"magenta","cyan")
# ---- pont : fumée, bulles, colonnes lentes
t=B(105); stop(t,*TOUT); eteindre(t,"pars","leds","led_dj_haut","lyresbis"); allumer(t,"cyan","lyres",AV,"booth"); ecr(t,"demon-pont"); fumee(t,"cyan",14)
at(t,"lumiere couleur wozorfoz cyan","lumiere viser lyres 0 -75 38",f"lumiere balayage {AV} -20 20 76 0 70 miroir","lumiere couleur led_dj_bas cyan","lumiere chenillard led_dj_bas 10 2",
   "eclairage niveau washs 3 60","eclairage niveau fosse 2 60","eclairage niveau decoupes 11 40","public scintille cyan")
at(B(107),"lumiere balayage lyres -20 20 76 3 -60")
ecr(B(109),"demon-pont")
at(B(110),"lumiere allumer lyresbis rose","lumiere balayage lyresbis -25 25 38 2 -40","lumiere allumer leds rose",f"lumiere chenillard leds {T2} 4","public vague cyan rose 38","eclairage niveau washs 8 76",f"lumiere chenillard {AV} {T1} 2 centre")
at(B(112),"lumiere strobe lyres 4",f"lumiere couleur {AV} rose",f"lumiere viser {AV} 0 85 34","public vague rose blanc 19","lumiere chenillard leds 2.381 4 centre")
silence(113)
# ---- final
refrain(114,16,"rose","blanc","demon-final",2)
at(B(122),"public arcenciel 5",f"lumiere arcenciel {AV} {T2} 1",f"lumiere chenillard lyres {T2} 3 arriere","lumiere strobe wozorfoz 4")
at(B(124),"lumiere stop wozorfoz","lumiere allumer wozorfoz rose")
at(B(126),"laser allumer lasers rose","laser vague lasers 80 8 38 28")
at(B(128),"laser couleur lasers blanc","laser ciseaux lasers 80 19 26","lumiere stop lyres","lumiere balayage lyres -45 45 10 0 -20 miroir","pyro co2 co2 25 8",f"lumiere stop {AV}",f"lumiere allumer {AV} blanc",f"lumiere eventail {AV} 60 40 5","public couleur blanc")
# ---- fin
t=B(130); stop(t,*TOUT); eteindre(t,"pars","leds","led_dj_haut","led_dj_bas","lyresbis"); ecr(t,"demon-fin")
at(t,"laser stop lasers","laser eventail lasers 80 40 12","laser couleur lasers rose"); at(B(131),"laser eteindre lasers")
at(t,"pyro flamme flammes 30 7","pyro co2 co2 30 8","lumiere flash tout 5","eclairage flash blinders 6 15 24","lumiere couleur lyres rose","lumiere viser lyres 0 15 50",
   f"lumiere couleur {AV} rose",f"lumiere viser {AV} 0 88 50","public scintille rose","eclairage niveau washs 0 60","eclairage niveau decoupes 6 60","eclairage niveau fosse 3 60"); fumee(t,"rose",8)
at(256,"lumiere eteindre lyres",f"lumiere eteindre {AV}","lumiere eteindre booth")
at(DUR-2,"public eteindre","lumiere eteindre wozorfoz","eclairage noir 40","ecran noir centre","ecran noir cote_g","ecran noir cote_d")

ev.sort(key=lambda x:x[0])
fmt=lambda ms:f"{ms//60000}:{(ms//1000)%60:02d}.{(ms%1000)//10:02d}"; q=json.dumps
L=["# DEMON'S SHOT (Aiobahn +81 feat. DEMONDICE), 126 BPM — chorégraphie du concert des 9 ans",
"# intro 0:00 · couplet 0:17 · pré-refrain 1:01 · montée 1:13 · refrain 1:18 · couplet 1:49 · passage lourd 2:06",
"#   · couplet 2:21 · pré-refrain 2:35 · montée 2:46 · refrain 2:52 · pont 3:22 · final 3:39 · fin 4:10",
'morceau: "demons-shot"','enceinte: "scenemain"','piste: "local://demons-shot.mp3"','enchainer: "4:13.00"','fondu: 0.5','offset: 0',f'duree: "{fmt(int(DUR*1000))}"','actions:']
i=0
while i<len(ev):
    t=ev[i][0]; g=[]
    while i<len(ev) and ev[i][0]==t: g.append(ev[i][1]); i+=1
    if len(g)==1: L+=[f'  - t: "{fmt(t)}"',f'    commande: {q(g[0])}']
    else: L+=[f'  - t: "{fmt(t)}"','    commandes:']+[f'      - {q(c)}' for c in g]
open('demons-shot.yml','w').write("\n".join(L)+"\n")
c=__import__("collections").Counter(e[0] for e in ev); print(len(ev),"commandes ; max",c.most_common(4))
