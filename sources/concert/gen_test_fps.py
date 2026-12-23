"""Banc d'essai FPS : chaque ingrédient du show tout seul pendant 10 s, puis tout ensemble."""
import json
D,G=10,2
RAZ=["laser eteindre tout","lumiere stop tout","lumiere eteindre tout","public eteindre","eclairage niveau tout 0 0","ecran noir centre","ecran noir cote_g","ecran noir cote_d"]
ECR=["ecran afficher centre demon-refrain-c boucle","ecran afficher cote_g demon-refrain-s boucle","ecran afficher cote_d demon-refrain-s boucle"]
LAS=["laser allumer lasers vert","laser vague lasers 80 8 38 28"]
SUS=["lumiere viser lyresbis 0 -10 0","lumiere allumer lyres vert","lumiere allumer lyresbis vert","lumiere balayage lyres -35 35 19 1 -40 miroir"]
AVT=["lumiere allumer lyres_av vert","lumiere eventail lyres_av 60 30 4"]
RES=[f"lumiere allumer {x} vert" for x in("pars","leds","led_dj_bas","led_dj_haut","booth","wozorfoz")]
FUM=[f"pyro fumee fumees {D*20-20} vert"]; FLA=["pyro flamme flammes 60 7","pyro co2 co2 60 8"]
PUB=["public distribuer","public vague vert rose 19"]; FL=["eclairage flash blinders 4 15 12"]
S=[("Scène vide",[],[]),("Écrans",ECR,[]),("Lasers",LAS,[]),("Lyres suspendues",SUS,[]),("Lyres de face",AVT,[]),("PAR et LED",RES,[]),("Fumée",FUM,[]),("Flammes et CO2",FLA,[(5,FLA)]),
 ("Flashs d'éclairage",FL,[(k*2,FL) for k in range(1,5)]),("Bâtons du public",PUB,[]),("TOUT ENSEMBLE",ECR+LAS+SUS+AVT+RES+FUM+FLA+PUB+FL,[(k*2,FL) for k in range(1,5)]+[(5,FLA)])]
ev={}
at=lambda t,c: ev.setdefault(round(t,2),[]).extend(c)
for i,(n,c,plus) in enumerate(S):
    t=i*(D+G); at(t,RAZ); at(t+G,c)
    for dt,x in plus: at(t+G+dt,x)
    for k in range(0,D+G,2): at(t+k,["minecraft:title @a actionbar "+json.dumps({"text":f"Test {i}/{len(S)-1} : {n}"+(" — prépare-toi" if k==0 else ""),"color":"yellow"},ensure_ascii=False)])
F=len(S)*(D+G); at(F,RAZ+["minecraft:title @a actionbar "+json.dumps({"text":"Test terminé","color":"green"},ensure_ascii=False)])
L=["# Banc d'essai FPS : /seq play test-fps",'morceau: "test-fps"',f'duree: "{F//60}:{F%60+2:02d}.00"',"actions:"]
for t in sorted(ev):
    L+=[f'  - t: "{int(t)//60}:{t%60:05.2f}"',"    commandes:"]+["      - "+json.dumps(c,ensure_ascii=False) for c in ev[t]]
open("concert/test-fps.yml","w").write("\n".join(L)+"\n")
