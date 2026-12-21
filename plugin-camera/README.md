# WzCamera — les caméras du direct

Pour retransmettre le concert (Discord, OBS) à ceux qui ne peuvent pas se connecter. Un **caméraman** (un compte connecté en spectateur sur un PC qui diffuse) voit à travers une caméra invisible que la régie, ou le Séquenceur, déplace : plans fixes, coupes, travellings et orbites fluides.

## Préparer

1. Va à chaque endroit intéressant, regarde ce que la caméra doit cadrer, et tape `/camera plan <nom>` : `face`, `fosse`, `dj`, `drone`, `cote_g`…
2. Connecte le compte caméraman, puis `/camera operateur cam1 <pseudo>`. Il passe en spectateur, accroché à la caméra du canal `cam1`. Sur son PC : F1 pour masquer l'interface, puis « Go Live » sur Discord ou OBS.
3. Plusieurs caméramans = plusieurs canaux (`cam1`, `cam2`…) : OBS passe de l'un à l'autre.

## Réaliser

| Commande | Effet |
| --- | --- |
| `/camera coupe <canal> <plan>` | Changement de plan sec |
| `/camera aller <canal> <plan> [ticks] [lineaire]` | Travelling fluide depuis la position actuelle (80 ticks par défaut, départ et arrivée en douceur) |
| `/camera travelling <canal> <départ> <arrivée> <ticks>` | Travelling d'un plan à un autre |
| `/camera orbite <canal> <centre> <rayon> <hauteur> <ticks par tour> [inverse]` | Tourne autour d'un point en le regardant |
| `/camera pister <canal> <joueur> [plan]` | Garde un joueur dans le cadre, même s'il bouge sans prévenir. Avec un plan : la caméra reste à cet endroit et tourne pour le suivre (comme une tête motorisée). Sans plan : elle l'accompagne en gardant la même distance et le même angle qu'au départ. Mouvements lissés |
| `/camera suivre <canal> <joueur>` | Vue subjective d'un joueur (le DJ, un orateur) |
| `/camera stop <canal>` | Fige la caméra |
| `/camera plans` / `liste` / `liberer <canal>` | Plans enregistrés, canaux, libérer un caméraman |

Toutes ces commandes vont dans une timeline du Séquenceur : la réalisation du direct est alors calée sur la musique (une coupe sur chaque drop, une orbite sur le pont…).

## Le son du direct

Le caméraman entend ce qu'on entend à la position de la caméra (Plasmo Voice). Pour un son constant, placer une enceinte près des plans principaux, ou capter le son du morceau directement dans OBS.
