"""Chorégraphie de « Neurotoxin » : grille fixe à 174 BPM, mesure 0 à 1,062 s."""
import json
P=60/174; T0=1.062; DUR=199.5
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
T1,T2,T4=6.897,13.793,27.586      # un temps, deux temps, une mesure (en ticks)
# à ce tempo, tout vit à la mesure ou au demi-tempo : aucun flash plein à plus de 1,5 fois par seconde

def drop(m0,n,c1,c2,creux=(),vis="neuro-drop"):
    """Passage instrumental : lyres en ciseaux, éclats sur la caisse claire. creux : mesures où la batterie s'arrête."""
    t=B(m0); stop(t,*TOUT); allumer(t,c1,*SUSP,"leds","led_dj_haut","booth","wozorfoz"); allumer(t,c2,AV,"led_dj_bas"); eteindre(t,"pars"); ecr(t,vis)
    at(t,"pyro co2 co2 15 7","lumiere flash tout 4","eclairage flash blinders 4 15 10","eclairage niveau washs 10 0","eclairage niveau fosse 5 0","eclairage niveau decoupes 4 0",
       f"public vague {c1} {c2} 14","lumiere balayage lyres -40 40 14 0 -25 miroir",f"lumiere eventail lyresbis 35 -25 5",f"lumiere eventail {AV} 50 45 5",
       f"lumiere chenillard {AV} {T1} 3 rebond",f"lumiere alterner leds {c1} {c2} {T2}",f"lumiere chenillard led_dj_bas {T1} 3 centre")
    for k in range(1,n):
        t=B(m0+k)
        if m0+k in creux: at(t,"lumiere strobe lyres 5","eclairage niveau washs 3 4"); at(B(m0+k+1),"lumiere stop lyres","eclairage niveau washs 10 0","lumiere balayage lyres -40 40 14 0 -25 miroir","pyro co2 co2 10 6"); continue
        if k%8==0:
            ecr(t,vis); stop(t,AV); at(t,f"lumiere couleur lyres {c1}",f"lumiere couleur {AV} {c2}",f"lumiere eventail {AV} 50 45 6",f"lumiere chenillard {AV} {T1} 3 rebond",f"public vague {c1} {c2} 14","pyro flamme flammes 10 5")
        if k%8==4: stop(t,AV); at(t,f"lumiere couleur lyres {c2}",f"lumiere couleur {AV} {c1}",f"lumiere balayage {AV} -35 35 28 0 55 miroir",f"lumiere chenillard {AV} {T1} 3 centre",f"public alterner {c1} {c2} 14")
        if k%2==0: at(t,"eclairage flash blinders 3 14 9",f"lumiere eventail lyresbis {35 if k%4==0 else 10} {-25 if k%4==0 else -60} 8")
        else: at(B(m0+k,2),"lumiere flash leds 3")
def couplet(m0,n,c1,c2):
    """Couplet sans batterie : l'influx court d'une lyre à l'autre."""
    t=B(m0); stop(t,*TOUT); eteindre(t,"pars","led_dj_haut","leds"); allumer(t,c1,"lyres","booth","wozorfoz"); allumer(t,c2,"lyresbis",AV,"led_dj_bas"); ecr(t,"neuro-couplet"); fumee(t,c1,n*4*P)
    at(t,"lumiere viser lyres 0 -60 20",f"lumiere chenillard lyres {T1} 2 droite","lumiere balayage lyresbis -20 20 56 2 -70",f"lumiere viser {AV} 0 72 20",f"lumiere chenillard {AV} {T1} 2 gauche",f"lumiere chenillard led_dj_bas {T1} 2",
       "eclairage niveau washs 3 20","eclairage niveau fosse 2 20","eclairage niveau decoupes 10 20",f"public scintille {c1}")
    if n>=8: t=B(m0+4); stop(t,"lyres"); at(t,"lumiere balayage lyres -25 25 56 2 -55",f"lumiere chenillard {AV} {T1} 3 centre",f"lumiere allumer leds {c1}",f"lumiere chenillard leds {T1} 4",f"public vague {c1} {c2} 28","eclairage niveau washs 6 55")
def montee(m0):
    """6 mesures : le poison monte (vert), puis vire au rouge."""
    t=B(m0); stop(t,*TOUT); allumer(t,"vert",*SUSP,AV,"leds","led_dj_bas","led_dj_haut","booth"); ecr(t,"neuro-montee","unefois")
    at(t,f"lumiere viser {AV} 0 5 0","lumiere balayage lyres -30 30 28 0 -30 miroir","lumiere eventail lyresbis 15 -70 10",f"lumiere chenillard leds {T1} 4",f"lumiere chenillard led_dj_bas {T1} 4 centre",f"lumiere chenillard led_dj_haut {T1} 4 centre",
       "eclairage niveau washs 11 110","eclairage niveau fosse 4 110","eclairage niveau decoupes 4 20","public alterner vert blanc 14","eclairage flash blinders 3 14 8")
    at(B(m0,2),f"lumiere viser {AV} 0 82 120")
    for k in(1,2,3): at(B(m0+k),"lumiere flash leds 3","eclairage flash blinders 3 14 8")
    t=B(m0+4); at(t,*[f"lumiere couleur {x} rouge" for x in(*SUSP,AV,"leds","led_dj_bas","led_dj_haut","booth","wozorfoz")],"public vague rouge blanc 14","lumiere stop lyres","lumiere balayage lyres -30 30 14 0 -30 miroir",
       f"lumiere chenillard {AV} {T1} 3 bords","lumiere eventail lyresbis 45 -30 50"); fumee(t,"rouge",2*4*P)
    at(B(m0+5),"lumiere strobe lyresbis 7","lumiere allumer pars rouge",f"lumiere chenillard pars {T1/2:.3f} 3 centre","public vague rouge blanc 7")
def coupure(m0):
    """Un coup, puis deux mesures de vide : le pouls s'arrête, l'œil s'ouvre."""
    t=B(m0); stop(t,*TOUT); at(t,"eclairage flash blinders 5 15 12","pyro co2 co2 12 8"); eteindre(t,*TOUT,"booth","wozorfoz"); ecr(t,"neuro-coupure","unefois")
    at(t,"eclairage niveau tout 0 6","public eteindre"); allumer(B(m0+1,2),"rouge","wozorfoz")
def refrain(m0,n,vis="neuro-refrain",creux=(),laser=False,flammes=4):
    pal=[("vert","violet"),("violet","vert"),("vert","rouge"),("rouge","blanc")]
    for k in range(n):
        t=B(m0+k); c1,c2=pal[(k//4)%4]
        if k==0:
            stop(t,*TOUT); allumer(t,c1,*TOUT,"booth","wozorfoz"); ecr(t,vis)
            at(t,f"lumiere couleur {AV} {c2}","lumiere flash tout 4","pyro flamme flammes 20 7","pyro co2 co2 20 8","eclairage flash blinders 5 15 12","eclairage niveau washs 12 0","eclairage niveau fosse 6 0","eclairage niveau decoupes 4 0",
               "lumiere balayage lyres -45 45 14 0 -20 miroir","lumiere eventail lyresbis 40 -20 5",f"lumiere eventail {AV} 55 40 4",f"lumiere chenillard {AV} {T1} 3 centre",f"lumiere chenillard led_dj_bas {T1} 4 centre",f"lumiere arcenciel led_dj_haut {T1} 1",f"public vague {c1} {c2} 14")
            if laser: at(t,"laser allumer lasers vert","laser vague lasers 80 8 55 28")
            continue
        if m0+k in creux: at(t,"lumiere strobe lyres 7","eclairage niveau washs 4 4","public flash 5"); at(B(m0+k+1),"lumiere stop lyres","lumiere balayage lyres -45 45 14 0 -20 miroir","eclairage niveau washs 12 0","pyro co2 co2 12 7"); 
        elif k%2==0: at(t,"eclairage flash blinders 4 15 10")
        else: at(t,"lumiere flash pars 3")
        if k%flammes==0: at(t,"pyro flamme flammes 10 5")
        if k%4==0:
            at(t,*[f"lumiere couleur {x} {c1}" for x in(*SUSP,"leds","pars","led_dj_bas","booth","wozorfoz")],f"lumiere couleur {AV} {c2}",f"public {'vague' if k%8==0 else 'alterner'} {c1} {c2} 14"); stop(t,AV)
            at(t,*([f"lumiere eventail {AV} 55 40 6",f"lumiere chenillard {AV} {T1} 3 centre","lumiere eventail lyresbis 40 -20 8"] if k%8==0 else [f"lumiere balayage {AV} -40 40 28 0 50 miroir",f"lumiere chenillard {AV} {T1} 3 rebond","lumiere eventail lyresbis 15 -50 8"]))
            if laser: at(t,f"laser couleur lasers {c1}",("laser ciseaux lasers 80 55 26","laser vague lasers 80 8 55 28","laser balayage lasers 40 35 55 30","laser tunnel lasers 26 83 34")[(k//4)%4])
        if k%8==0: ecr(t,vis); at(t,"pyro co2 co2 12 6","lumiere flash tout 3")
def pont(m0,n):
    t=B(m0); stop(t,*TOUT); eteindre(t,"pars","leds","led_dj_haut","lyresbis"); allumer(t,"vert","lyres",AV,"booth","led_dj_bas","wozorfoz"); ecr(t,"neuro-pont"); fumee(t,"vert",n*4*P)
    at(t,"laser eteindre tout","lumiere viser lyres 0 -78 30",f"lumiere viser {AV} 0 80 30",f"lumiere chenillard {AV} {T2} 2 centre",f"lumiere chenillard led_dj_bas {T2} 2","eclairage niveau washs 3 30","eclairage niveau fosse 2 30","eclairage niveau decoupes 10 30","public scintille vert")

# ---- entrée : pas de remise à noir, pour s'enchaîner à la suite du morceau précédent
at(0,"laser eteindre tout","lumiere stop tout","lumiere eteindre pars","lumiere eteindre leds","lumiere eteindre led_dj_haut","lumiere viser lyres 0 -85 30",f"lumiere viser {AV} 0 85 30","public distribuer","eclairage niveau washs 0 20","eclairage niveau fosse 2 20","eclairage niveau decoupes 4 20")
ecr(0.25,"neuro-intro","unefois"); fumee(0,"vert",7)
at(B(1),"lumiere allumer lyres vert","lumiere allumer booth vert","lumiere couleur wozorfoz vert","lumiere remplir wozorfoz 9","public scintille vert")
at(B(3),f"lumiere allumer {AV} violet",f"lumiere chenillard {AV} {T1} 2 centre","lumiere couleur led_dj_bas violet",f"lumiere chenillard led_dj_bas {T1} 2","eclairage niveau washs 6 24")
at(B(4,2),"lumiere strobe lyres 7")
drop(5,16,"vert","rouge",creux=(12,))
couplet(21,8,"violet","vert")
montee(29); coupure(35)
refrain(37,16,creux=(52,))
drop(53,18,"rouge","violet",creux=(62,))
pont(71,4)
# ---- deuxième couplet : d'abord avec la batterie, puis sans
drop(75,8,"violet","vert",vis="neuro-couplet")
couplet(83,8,"vert","violet")
montee(91); coupure(97)
# ---- passage lourd : signal cassé, tout en rouge, à demi-tempo
t=B(99); stop(t,*TOUT); allumer(t,"rouge",*SUSP,AV,"leds","led_dj_bas","led_dj_haut","booth","wozorfoz"); ecr(t,"neuro-lourd"); fumee(t,"rouge",7*4*P)
at(t,"pyro flamme flammes 25 7","pyro co2 co2 25 8","lumiere flash tout 5","eclairage flash blinders 5 15 14","eclairage niveau washs 9 0","eclairage niveau fosse 5 0","public couleur rouge",
   f"lumiere arcenciel led_dj_haut {T1} 1","laser allumer lasers rouge","laser eventail lasers 80 24 6")
for k in range(7):
    t=B(99+k); a=k%2==0
    at(t,f"lumiere eventail {AV} {60 if a else 15} {30 if a else 75} 6",f"lumiere eventail lyres {5 if a else 45} {-75 if a else -30} 6",f"lumiere eventail lyresbis {45 if a else 5} {-30 if a else -70} 6",f"lumiere couleur {AV} {'rouge' if a else 'blanc'}")
    if k: at(t,"eclairage flash blinders 4 15 12","public flash 4")
    at(B(99+k,2),"lumiere flash leds 4")
at(B(101),"laser ciseaux lasers 80 55 26")
at(B(103),"laser couleur lasers blanc","laser tunnel lasers 26 55 36","pyro flamme flammes 25 7","pyro co2 co2 25 8","lumiere allumer pars rouge","lumiere strobe pars 7","lumiere flash tout 5")
t=B(106); stop(t,*TOUT); eteindre(t,*TOUT,"booth"); at(t,"laser eteindre lasers","eclairage niveau tout 0 8","public eteindre","ecran noir cote_g","ecran noir cote_d","ecran afficher centre neuro-coupure-c unefois")
# ---- deuxième refrain
refrain(107,16,creux=(114,118,122),laser=True)
# ---- final : 16 mesures, puis les 2 dernières au maximum
refrain(123,16,"neuro-final",laser=True,flammes=2)
at(B(131),"public arcenciel 7",f"lumiere arcenciel {AV} {T1} 1")
at(B(135),"lumiere strobe wozorfoz 7")
at(B(137),"lumiere stop wozorfoz","lumiere allumer wozorfoz blanc","laser couleur lasers blanc","laser ciseaux lasers 80 28 26",f"lumiere stop {AV}",f"lumiere allumer {AV} blanc",f"lumiere eventail {AV} 60 40 5","public couleur blanc","pyro co2 co2 25 8","lumiere flash tout 4")
# ---- sortie : 4 mesures qui s'éteignent
t=B(139); pont(139,4); at(t,"pyro flamme flammes 25 7","eclairage flash blinders 5 15 20","lumiere couleur wozorfoz vert")
t=B(143); stop(t,*TOUT); ecr(t,"neuro-fin"); at(t,"lumiere flash booth 6","lumiere eteindre led_dj_bas","lumiere viser lyres 0 15 50",f"lumiere viser {AV} 0 88 40","eclairage niveau washs 0 50","eclairage niveau decoupes 6 40")
eteindre(B(144),"lyres"); eteindre(B(144,2),AV,"booth")
at(DUR-.4,"public eteindre","lumiere eteindre wozorfoz","eclairage noir 30","ecran noir centre","ecran noir cote_g","ecran noir cote_d")

ev.sort(key=lambda x:x[0])
fmt=lambda ms:f"{ms//60000}:{(ms//1000)%60:02d}.{(ms%1000)//10:02d}"; q=json.dumps
L=["# Neurotoxin (Neuro-sama, musique de Camellia), 174 BPM — chorégraphie du concert des 9 ans",
"# intro 0:00 · drop 0:08 · couplet 0:30 · montée 0:41 · coupure 0:49 · refrain 0:52 · drop 2 1:14 · pont 1:39 · couplet 2 1:44",
"#   · montée 2:06 · coupure 2:15 · passage lourd 2:17 · refrain 2 2:28 · final 2:50 · sortie 3:12 · fin 3:18",
'morceau: "neurotoxin"','enceinte: "scenemain"','piste: "local://neurotoxin.mp3"','enchainer: "3:18.30"','fondu: 0.5','offset: 0',f'duree: "{fmt(int(DUR*1000))}"','actions:']
i=0
while i<len(ev):
    t=ev[i][0]; g=[]
    while i<len(ev) and ev[i][0]==t: g.append(ev[i][1]); i+=1
    if len(g)==1: L+=[f'  - t: "{fmt(t)}"',f'    commande: {q(g[0],ensure_ascii=False)}']
    else: L+=[f'  - t: "{fmt(t)}"','    commandes:']+[f'      - {q(c,ensure_ascii=False)}' for c in g]
open('neurotoxin.yml','w').write("\n".join(L)+"\n")
c=__import__("collections").Counter(e[0] for e in ev); print(len(ev),"commandes ; max",c.most_common(4))
