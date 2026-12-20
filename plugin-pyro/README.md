# WzPyro — pyrotechnie de scène sans danger

Plugin Paper 1.21.9 pour le concert de Wôzorfôz. Tous les effets sont faits avec des particules, des sons et des feux d'artifice **qui ne blessent personne** : aucun bloc posé, aucun feu allumé, aucun dégât.

Il est léger : rien ne tourne quand aucun effet n'est lancé, et un effet en cours n'envoie que quelques paquets de particules par tick.

## Installation

1. Télécharger `wz-pyro-x.y.z.jar` dans la release **plugin-pyro** du dépôt.
2. Le mettre dans `plugins/`, puis redémarrer.

## Enregistrer les appareils

Une **cible** est un nom d'appareil, un groupe ou `tout`.

| Commande | Effet |
| --- | --- |
| `/pyro ajouter <nom> [groupe]` | En visant un **lance-flammes**, un **canon à CO2** ou une **machine à fumée** de `wz_scene` (à moins de 2 blocs du bloc visé). Le type et la direction sont repris de l'objet. |
| `/pyro point <nom> [groupe]` | Point de tir libre à ta position, dans la direction où tu regardes (feux d'artifice, confettis, étincelles…). |
| `/pyro groupe <cible> <groupe>` | Change le groupe (`-` pour l'enlever). |
| `/pyro liste` / `/pyro retirer <nom>` | Liste / retire de la liste (l'objet reste posé). |

Les appareils sont gardés dans `plugins/WzPyro/pyro.yml`.

## Effets

Durées en ticks (20 ticks = 1 s).

| Commande | Effet | Par défaut |
| --- | --- | --- |
| `/pyro flamme <cible> [ticks] [hauteur]` | Colonne de flammes avec souffle et fumée en haut ; elle éclaire vraiment autour d'elle pendant le tir | 20 ticks, 5 blocs |
| `/pyro co2 <cible> [ticks] [hauteur]` | Jet de CO2 blanc dans l'axe de la buse (relevée de 22,5°), avec sifflement ; la hauteur est la longueur du jet | 30 ticks, 6 blocs |
| `/pyro fumee <cible> [ticks] [couleur]` | Nappe de fumée au sol devant la machine, blanche ou colorée | 200 ticks, blanc |
| `/pyro etincelles <cible> [ticks] [hauteur]` | Fontaine d'étincelles | 60 ticks, 3 blocs |
| `/pyro confettis <cible> [ticks] [hauteur]` | Explosion puis pluie de confettis de couleur sur 6 blocs autour | 80 ticks, 8 blocs |
| `/pyro feu <cible> <forme> [couleurs] [puissance]` | Feu d'artifice sans dégât. Formes : `boule`, `grosse_boule`, `etoile`, `explosion`, `creeper`. Couleurs séparées par des virgules. Puissance 1 à 3 | `or,rouge`, 2 |
| `/pyro stop <cible>` | Arrête les effets en cours | |

Couleurs : blanc, rouge, orange, jaune, or, vert, cyan, bleu, violet, magenta, rose.

Les sons passent par la catégorie **Musique/Jukebox** : un joueur qui baisse ce volume les entend moins.

## Exemples

```
/pyro ajouter flammes_g flammes
/pyro ajouter flammes_d flammes
/pyro flamme flammes 30 6
/pyro fumee fumees 400 violet
/pyro point feu1 final
/pyro feu final grosse_boule or,blanc 3
```

Le Séquenceur enverra ces mêmes commandes en rythme avec la musique.
