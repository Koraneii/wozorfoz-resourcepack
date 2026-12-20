# WzLumieres — lumières de scène

Plugin Paper 1.21.9 qui donne des faisceaux aux **lyres** et aux **PAR** posés par le datapack `wz_scene`.

## Pourquoi il est léger

- Un faisceau est **une seule entité d'affichage** (verre teinté étiré, pleinement lumineux), créée seulement quand le projecteur est allumé et jamais enregistrée dans le monde.
- Les mouvements sont **lissés par le jeu du joueur** : le serveur envoie seulement l'orientation d'arrivée et la durée, une fois par mouvement. Socle, tête et faisceau utilisent la même interpolation et bougent donc ensemble.
- La boucle ne travaille que pour les effets en cours (balayage, strobe), et seulement aux ticks où quelque chose change.

## Mise en place

1. Poser les lyres et les PAR avec `/function wz_scene:objets`.
2. Viser chaque objet et l'enregistrer : `/lumiere ajouter <nom> [groupe]`, par exemple `/lumiere ajouter lyre1 lyres`.
3. Tester : `/lumiere allumer lyres bleu`, puis `/lumiere balayage lyres -40 40 30`.

## Commandes (permission `wzlumieres.admin`, op par défaut)

Une **cible** est un nom de projecteur, un groupe ou `tout`.

| Commande | Effet |
| --- | --- |
| `/lumiere allumer <cible> [couleur]` | Allume le faisceau |
| `/lumiere eteindre <cible>` | Éteint et arrête les effets |
| `/lumiere couleur <cible> <couleur>` | Change la couleur |
| `/lumiere viser <cible> <pan> <inclinaison> [ticks]` | Oriente les lyres (pan + = vers la droite du projecteur, inclinaison + = vers le haut), mouvement lissé sur `ticks` |
| `/lumiere pointer <cible> <x> <y> <z> [ticks]` | Toutes les lyres visent le même point (croisement de faisceaux) |
| `/lumiere balayage <cible> <pan_min> <pan_max> <ticks> [décalage] [inclinaison]` | Va-et-vient permanent ; `décalage` décale chaque lyre du groupe (effet de vague) |
| `/lumiere strobe <cible> <ticks>` | Clignotement (0 = arrêt) |
| `/lumiere stop <cible>` | Arrête balayage et strobe, garde la position |
| `/lumiere repos <cible> [ticks]` | Retour à la position de repos |
| `/lumiere liste`, `retirer <nom>`, `groupe <cible> <groupe>` | Gestion |

Couleurs : blanc, rouge, orange, jaune, vert, vert_fonce, cyan, bleu_clair, bleu, violet, magenta, rose.

Les commandes marchent depuis la console : le Séquenceur les appellera par `commande`.

## Réglages (`config.yml`)

Longueur et largeur des faisceaux (lyres et PAR), distance d'affichage.
