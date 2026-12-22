import json, numpy as np
B=json.load(open('beats.json'))
bt=np.array(B['beats']); dur=B['dur']
ev=[]
def at(t,*cmds):
    for c in cmds: ev.append((round(t*1000/50)*50, c))
def bi(t): return int(np.argmin(abs(bt-t)))   # indice du temps le plus proche
def beat(i): return float(bt[min(i,len(bt)-1)])
def bar(t0,n): return beat(bi(t0)+4*n)       # n-ième mesure après t0

ALL=["lyres","lyresbis","pars","leds","led_dj_bas","led_dj_haut"]
T1,T2=10.909,5.4545      # un temps, un demi-temps en ticks (110 BPM)
AV="lyres_av"            # 8 lyres au sol, face à la fosse (inclinaison positive = vers le ciel)
def allumer(t,col,*cibles):
    at(t,*[f"lumiere allumer {c} {col}" for c in cibles])
def stop(t,*cibles): at(t,*[f"lumiere stop {c}" for c in cibles])

def ecrans(t,nom,mode="boucle"):
    at(t,f"ecran afficher centre {nom}-c {mode}",f"ecran afficher cote_g {nom}-s {mode}",f"ecran afficher cote_d {nom}-s {mode}")

def fumee(t,col,sec): at(t,f"pyro fumee fumees {int(sec*20)} {col}")
def public(t,*cmds): at(t,*[f"public {c}" for c in cmds])

def section_couplet(t0,t1,c1,c2):
    """Couplet énergique : lyres en éventail, lyresbis en balayage, PAR et LED alternés, blinders toutes les 2 mesures."""
    stop(t0,*ALL)
    allumer(t0,c1,"lyres","lyresbis","pars","leds","led_dj_haut")
    at(t0,f"lumiere eventail lyres 35 -25 10", f"lumiere balayage lyresbis -30 30 22 2 -20",
       f"lumiere alterner leds {c1} {c2} {T1}", f"lumiere chenillard led_dj_bas 6 3", f"lumiere couleur led_dj_bas {c1}",
       f"lumiere allumer booth {c1}", "eclairage niveau washs 8 20", "eclairage niveau fosse 4 20")
    # au sol : ciseaux lents vers le ciel dans l'autre couleur ; public : gauche / droite sur le temps
    stop(t0,AV); allumer(t0,c2,AV)
    at(t0,f"lumiere balayage {AV} -30 30 43 0 55 miroir",f"public alterner {c1} {c2} 11")
    n=0
    while bar(t0,n)<t1-0.3:
        tb=bar(t0,n)
        if n%8==0: ecrans(tb,"evil-couplet")
        if n%2==0: at(tb,"eclairage flash blinders 3 15 8")
        else: at(tb,"lumiere flash pars 3")
        if n==4: at(tb,f"lumiere couleur lyres {c2}",f"lumiere eventail lyres 50 -15 20",
                    f"lumiere couleur {AV} {c1}",f"lumiere eventail {AV} 40 40 20",f"lumiere chenillard {AV} {T2} 2 centre",f"public vague {c2} {c1} 43")
        n+=1
    return n

def montee(t0,t1,col):
    ecrans(t0,"evil-montee","unefois")
    # les lyres continuent leur vague de la pause (sinon elles se figent) et accélèrent à mi-montée
    stop(t0,*[c for c in ALL if c!="lyres"])
    at(t0,"lumiere eteindre pars","lumiere eteindre leds",f"lumiere allumer lyresbis {col}",
       "lumiere balayage lyresbis -20 20 22 0 -15 miroir",f"lumiere couleur led_dj_bas {col}","lumiere chenillard led_dj_bas 4 2",
       f"lumiere couleur led_dj_haut {col}","lumiere chenillard led_dj_haut 4 2","eclairage niveau washs 4 40",
       f"lumiere stop {AV}",f"lumiere viser {AV} 0 5 0",f"public vague bleu {col} 43")
    mid=bar(t0,2)
    at(mid,f"lumiere allumer {AV} {col}",f"lumiere viser {AV} 0 85 {int((t1-mid)*20)-10}",f"public vague violet {col} 21")
    at(mid,"lumiere balayage lyres -25 25 16 2 -55",f"lumiere couleur lyres {col}","lumiere chenillard led_dj_bas 2 3","lumiere chenillard led_dj_haut 2 3",f"lumiere allumer pars {col}","lumiere strobe pars 6")
    at(bar(t0,3),"lumiere strobe lyres 3","eclairage niveau washs 10 40",f"lumiere strobe {AV} 4",f"public vague rouge {col} 11")
    # coupure noire sur le dernier temps avant le drop
    last=beat(bi(t1)-1)
    at(last,"lumiere eteindre lyres","lumiere eteindre lyresbis","lumiere eteindre pars","lumiere eteindre leds",
       "lumiere eteindre led_dj_bas","lumiere eteindre led_dj_haut",f"lumiere stop {AV}",f"lumiere eteindre {AV}","public eteindre","eclairage niveau tout 0 0")

def drop(t0,t1,c1,c2,co2=True,flammes_toutes=4,visuel="evil-refrain"):
    stop(t0,*ALL)
    ecrans(t0,visuel)
    allumer(t0,c1,*ALL)
    at(t0,f"lumiere allumer booth {c1}",f"lumiere couleur wozorfoz {c1}","lumiere flash tout 4",
       "eclairage flash blinders 4 15 10","eclairage niveau washs 12 0","eclairage niveau fosse 6 0","pyro flamme flammes 20 6",
       "lumiere balayage lyres -45 45 11 0 -25 miroir","lumiere eventail lyresbis 40 -20 6",
       f"lumiere alterner leds {c1} {c2} 6","lumiere arcenciel led_dj_haut 3 1","lumiere chenillard led_dj_bas 3 3")
    stop(t0,AV); allumer(t0,c2,AV)
    at(t0,f"lumiere eventail {AV} 50 45 4",f"public vague {c1} {c2} 21","public flash 5")
    if co2: at(t0,"pyro co2 co2 25 7")
    n=1
    while bar(t0,n)<t1-0.3:
        tb=bar(t0,n)
        if n%8==0: ecrans(tb,visuel)
        at(tb,"eclairage flash blinders 3 15 8" if n%2==0 else "lumiere flash pars 3")
        if n%flammes_toutes==0: at(tb,"pyro flamme flammes 12 5")
        if n==4: at(tb,f"lumiere couleur lyres {c2}",f"lumiere couleur pars {c2}","lumiere eventail lyresbis 25 -35 6",
                    f"lumiere couleur {AV} {c1}",f"lumiere balayage {AV} -40 40 11 0 50 miroir",f"lumiere chenillard {AV} {T2} 3 rebond",f"public alterner {c1} {c2} 11")
        if n==6: at(tb,"lumiere strobe pars 3")
        if n==7: at(tb,"lumiere stop pars",f"lumiere couleur pars {c1}")
        n+=1
    # dernier temps fort
    lb=bar(t0,n-1)
    at(beat(bi(lb)+2),"pyro flamme flammes 10 6","lumiere flash tout 3","public flash 3")

def pause(t0,col,lyres_hauts=True):
    ecrans(t0,"evil-pause")
    stop(t0,*ALL)
    at(t0,"lumiere eteindre pars","lumiere eteindre leds","lumiere eteindre lyresbis","lumiere eteindre led_dj_haut",
       f"lumiere couleur lyres {col}","lumiere balayage lyres -25 25 33 2 -70",f"lumiere couleur led_dj_bas {col}",
       f"lumiere allumer booth {col}","eclairage niveau washs 0 40","eclairage niveau fosse 2 40","eclairage niveau decoupes 10 20",
       f"lumiere stop {AV}",f"lumiere eteindre {AV}",f"public scintille {col}")
    fumee(t0,col,7)

# ----------------------------------------------------------------- préparation et intro
at(0,"laser eteindre tout","lumiere eteindre tout","eclairage noir 0","ecran noir centre","ecran noir cote_g","ecran noir cote_d","lumiere repos lyres 0","lumiere repos lyresbis 0",f"lumiere repos {AV} 0","public distribuer","public eteindre")
at(beat(0),"eclairage niveau fosse 3 60","eclairage niveau decoupes 6 60")
ecrans(beat(0),"evil-intro")
fumee(beat(0),"violet",9)
public(bar(beat(0),2),"scintille violet")
at(bar(beat(0),1),"lumiere couleur wozorfoz rouge","lumiere remplir wozorfoz 9")
at(bar(beat(0),2),"lumiere allumer lyres violet","lumiere viser lyres 0 -85 40","lumiere allumer booth violet")
at(bar(beat(0),3),"lumiere couleur led_dj_bas rouge","lumiere chenillard led_dj_bas 3 2","lumiere strobe lyres 4")
at(beat(bi(8.80)-1),"lumiere stop lyres","lumiere eteindre led_dj_bas")
# ----------------------------------------------------------------- couplet 1
at(8.80,"pyro co2 co2 20 7")
section_couplet(8.80,35.0,"rouge","violet")
public(8.80,"flash 4")
at(30.60,"lumiere strobe leds 4")
at(32.79,"pyro flamme flammes 12 5","eclairage flash blinders 4 15 10")
at(beat(bi(32.79)+2),"pyro flamme flammes 12 6")
pause(beat(bi(35.0)),"bleu")
montee(43.72,52.43,"blanc")
drop(52.43,69.89,"rouge","magenta")
# ----------------------------------------------------------------- coupure, couplet 2
pause(69.89,"violet")
at(69.89,"lumiere eteindre wozorfoz","lumiere eteindre lyres","eclairage niveau decoupes 4 10")
at(72.07,"lumiere couleur wozorfoz violet","lumiere remplir wozorfoz 4")
at(74.12,"pyro co2 co2 15 6")
section_couplet(74.12,91.70,"violet","bleu")
public(74.12,"flash 4")
at(89.54,"pyro flamme flammes 15 6","eclairage flash blinders 4 15 10")
pause(beat(bi(91.70)+1),"bleu")
montee(100.45,109.16,"blanc")
# ----------------------------------------------------------------- refrain 2, long
drop(109.16,128.80,"rouge","blanc")
at(128.80,f"lumiere stop {AV}",f"lumiere couleur {AV} violet",f"lumiere viser {AV} 0 85 25","public scintille violet","lumiere stop pars","lumiere eteindre pars","lumiere strobe lyres 3","lumiere couleur lyresbis violet")
at(beat(bi(130.98)-1),"lumiere stop lyres")
drop(130.98,144.08,"magenta","rouge")
# ----------------------------------------------------------------- pont calme
stop(144.08,*ALL)
at(144.08,"lumiere eteindre pars","lumiere eteindre leds","lumiere eteindre lyresbis","lumiere eteindre led_dj_haut",
   "lumiere couleur lyres blanc","lumiere viser lyres 0 -60 30","lumiere couleur led_dj_bas bleu_clair",
   "lumiere couleur wozorfoz bleu_clair","lumiere allumer booth bleu","eclairage niveau washs 3 60",
   "eclairage niveau fosse 2 60","eclairage niveau decoupes 12 40")
ecrans(144.08,"evil-pont")
ecrans(bar(144.08,8),"evil-pont")
at(bar(144.08,2),"lumiere balayage lyres -20 20 44 3 -60")
# sur le pont : nappe de fumée bleue, rideaux de lumière très lents au sol, public qui scintille
at(144.08,f"lumiere stop {AV}",f"lumiere allumer {AV} bleu",f"lumiere viser {AV} 0 75 40","public scintille bleu_clair")
fumee(144.08,"bleu",14)
at(bar(144.08,4),f"lumiere balayage {AV} -20 20 86 0 65 miroir",f"lumiere chenillard {AV} {T1} 3 centre")
# ----------------------------------------------------------------- montée finale
at(161.52,f"lumiere eteindre {AV}","public vague bleu blanc 43","lumiere allumer leds blanc","lumiere chenillard leds 4 3","lumiere chenillard led_dj_bas 4 2")
at(166.02,f"lumiere stop {AV}",f"lumiere viser {AV} 0 0 0","public vague violet blanc 21","lumiere allumer lyresbis rouge","lumiere balayage lyresbis -25 25 22 2 -20",f"lumiere chenillard lyresbis {T2} 2 arriere","eclairage niveau washs 8 80")
at(170.25,f"lumiere allumer {AV} rouge",f"lumiere viser {AV} 0 85 115","public vague rouge blanc 21","lumiere allumer pars rouge","lumiere strobe pars 6","lumiere chenillard leds 2 4")
at(174.61,f"lumiere strobe {AV} 3","public vague rouge blanc 11","lumiere strobe lyres 3","lumiere couleur lyres rouge","lumiere strobe wozorfoz 4","lumiere chenillard led_dj_bas 2 3")
last=beat(bi(176.80)-1)
at(last,"lumiere stop lyres","lumiere stop wozorfoz","lumiere eteindre lyres","lumiere eteindre lyresbis","lumiere eteindre pars",
   "lumiere eteindre leds","lumiere eteindre led_dj_bas",f"lumiere stop {AV}",f"lumiere eteindre {AV}","public eteindre","eclairage niveau tout 0 0")
# ----------------------------------------------------------------- final
at(176.80,"lumiere allumer wozorfoz rouge")
drop(176.80,196.44,"rouge","blanc",flammes_toutes=2,visuel="evil-final")
at(187.71,"laser allumer lasers rouge","laser vague lasers 80 8 44 28","public arcenciel 4",f"lumiere arcenciel {AV} {T2} 1",f"lumiere chenillard lyres {T2} 3 arriere","pyro co2 co2 20 7","lumiere strobe wozorfoz 3")
at(189.89,"lumiere stop wozorfoz","lumiere allumer wozorfoz rouge")
at(194.26,"laser couleur lasers blanc","laser ciseaux lasers 80 22 26","lumiere stop lyres","lumiere balayage lyres -45 45 11 0 -25 miroir",f"lumiere stop {AV}",f"lumiere allumer {AV} blanc",f"lumiere eventail {AV} 60 40 4","public couleur blanc","pyro co2 co2 25 8","pyro flamme flammes 25 7","eclairage flash blinders 6 15 20")
# ----------------------------------------------------------------- fin
stop(196.44,*ALL)
ecrans(196.44,"evil-fin")
at(196.44,"laser eteindre lasers")
at(196.44,f"lumiere stop {AV}",f"lumiere couleur {AV} rouge",f"lumiere viser {AV} 0 88 80","public scintille rouge")
fumee(196.44,"rouge",10)
at(196.44,"lumiere eteindre lyresbis","lumiere eteindre pars","lumiere eteindre leds","lumiere eteindre led_dj_haut",
   "lumiere couleur lyres rouge","lumiere viser lyres 0 15 60","lumiere couleur led_dj_bas rouge",
   "eclairage niveau washs 0 80","eclairage niveau decoupes 6 80","eclairage niveau fosse 3 80")
at(205.0,f"lumiere eteindre {AV}","lumiere eteindre lyres","lumiere eteindre led_dj_bas","lumiere eteindre booth")
at(dur-4,"public eteindre","lumiere eteindre wozorfoz","eclairage noir 60","ecran noir centre","ecran noir cote_g","ecran noir cote_d")

ev.sort(key=lambda x:x[0])
fmt=lambda ms:f"{ms//60000}:{(ms//1000)%60:02d}.{(ms%1000)//10:02d}"
q=json.dumps
lines=["# Chorégraphie (version 2 : lyres au sol, fumée, bâtons du public) de BOOM « Evil », générée d'après l'analyse du morceau (112 BPM)",
       "# Structure : intro 0:00 · couplet 0:09 · pause 0:35 · montée 0:44 · refrain 0:52 · couplet 1:14 · pause 1:32",
       "#   · montée 1:40 · refrain 1:49 → 2:24 · pont 2:24 · montée 2:41 · final 2:57 · fin 3:16",
       f'morceau: "boom-evil"', 'enceinte: "scenemain"', 'piste: "1"          # n° du morceau dans la playlist de scenemain (ou "local://boom-evil.mp3")',
       'enchainer: "3:23.50"  # dans une setlist, le morceau suivant démarre ici', 'fondu: 2.5', "offset: 0", f'duree: "{fmt(int(dur*1000))}"', "actions:"]
i=0
while i<len(ev):
    t=ev[i][0];g=[]
    while i<len(ev) and ev[i][0]==t: g.append(ev[i][1]); i+=1
    if len(g)==1: lines+= [f'  - t: "{fmt(t)}"', f'    commande: {q(g[0])}']
    else: lines+= [f'  - t: "{fmt(t)}"', '    commandes:']+[f'      - {q(c)}' for c in g]
open('boom-evil.yml','w').write("\n".join(lines)+"\n")
c=__import__("collections").Counter(e[0] for e in ev); print("maximum au même instant :",c.most_common(3))
print(len(ev),"commandes,",len(set(e[0] for e in ev)),"instants")
