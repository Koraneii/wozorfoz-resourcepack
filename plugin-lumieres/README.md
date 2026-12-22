# WzLumieres — lumières de scène

Plugin Paper 1.21.9 qui donne des faisceaux aux **lyres** et aux **PAR**, et allume les **barres LED**, posés par le datapack `wz_scene`.

Les lyres bougent ; les PAR se règlent une fois avec `/lumiere incliner` ; les barres LED sont fixes (allumage, couleur, strobe et effets de groupe).

## Pourquoi il est léger

- Un faisceau est **une seule entité d'affichage** (verre teinté étiré, pleinement lumineux), créée seulement quand le projecteur est allumé et jamais enregistrée dans le monde.
- Les mouvements sont **lissés par le jeu du joueur** : le serveur envoie seulement l'orientation d'arrivée et la durée, une fois par mouvement. Socle, tête et faisceau utilisent la même interpolation et bougent donc ensemble.
- La boucle ne travaille que pour les effets en cours (balayage, strobe), et seulement aux ticks où quelque chose change.

## Mise en place

1. Poser les lyres et les PAR avec `/function wz_scene:objets`.
2. Viser chaque objet et l'enregistrer : `/lumiere ajouter <nom> [groupe]`, par exemple `/lumiere ajouter lyre1 lyres`.
3. Au centre de la scène, en regardant le public : `/lumiere scene`. Toutes les lyres partagent alors le même repère, et le plugin sait lesquelles sont à gauche ou à droite.
4. Tester : `/lumiere allumer lyres bleu`, puis `/lumiere eventail lyres 30 -60` ou `/lumiere balayage lyres -40 40 30 0 -45 miroir`.

## Commandes (permission `wzlumieres.admin`, op par défaut)

Une **cible** est un nom de projecteur, un groupe, `tout`, une **zone** vue du public (`avant`, `arriere`, `milieu`, `gauche`, `droite`, `centre`, combinables : `avant-gauche`), ou un groupe suivi d'une zone (`lyres.arriere`). Les zones demandent le repère `/lumiere scene`. Avec le repère, les projecteurs d'une cible sont pris de gauche à droite : le `décalage` d'un balayage fait une vague qui traverse la scène.

| Commande | Effet |
| --- | --- |
| `/lumiere allumer <cible> [couleur]` | Allume le faisceau |
| `/lumiere eteindre <cible>` | Éteint et arrête les effets |
| `/lumiere couleur <cible> <couleur>` | Change la couleur |
| `/lumiere scene` | Enregistre le repère de scène (au centre de la scène, en regardant le public) et affiche la répartition avant/arrière et gauche/droite |
| `/lumiere viser <cible> <pan> <inclinaison> [ticks]` | Toutes les lyres visent dans la même direction (pan 0 = droit vers le public, + = vers la droite vue du public ; inclinaison + = vers le haut), mouvement lissé sur `ticks` |
| `/lumiere eventail <cible> <ouverture> <inclinaison> [ticks]` | Symétrique : lyres de gauche et de droite s'ouvrent vers l'extérieur (ouverture négative = vers le centre) |
| `/lumiere pointer <cible> <x> <y> <z> [ticks]` | Toutes les lyres visent le même point (croisement de faisceaux) |
| `/lumiere balayage <cible> <pan_min> <pan_max> <ticks> [décalage] [inclinaison] [miroir]` | Va-et-vient permanent ; `décalage` décale chaque lyre du groupe (effet de vague) ; `miroir` inverse le mouvement des lyres de gauche (symétrie) |
| `/lumiere strobe <cible> <ticks>` | Clignotement (0 = arrêt), compatible avec un balayage en cours |
| `/lumiere incliner <cible> <inclinaison> [pan] [ticks]` | Règle l'orientation des PAR, enregistrée : -90 = vers le sol, 0 = horizontal, 90 = vers le ciel ; pan + = vers la droite du PAR. Posés, ils sont à -22,5 (suspendus) ou 22,5 (au sol) |
| `/lumiere remplir <cible> <ticks>` | Allume un à un, de gauche à droite vu du public, et laisse allumé (lettres WÔZORFÔZ, IX) |
| `/lumiere longueur <cible> <blocs>` | Longueur des faisceaux, enregistrée par projecteur (0 = valeur de `config.yml`) |
| `/lumiere style <fondu\|verre>` | Cônes du resource pack qui se dissolvent au bout (défaut), ou anciens faisceaux pleins |
| `/lumiere placer <cible> <ticks> <viser\|eventail\|balayage> …` | Met les lyres **éteintes** en position dans le noir, avant de les rallumer. WzSequenceur 1.2.0 le fait tout seul dans les timelines |
| `/lumiere chenillard <cible> <ticks> [nb] [sens]` | Les projecteurs s'allument à tour de rôle (nb pas allumés en même temps). Sens : `droite` (défaut), `gauche`, `rebond` (aller-retour), `centre` (du milieu vers les bords), `bords`, `arriere` (de l'avant vers le fond, toutes les poutres ensemble), `avant`. Se combine avec `viser`, `eventail` et `balayage` |
| `/lumiere arcenciel <cible> <ticks> [écart]` | Les couleurs tournent ; avec un écart, chaque voisin est décalé d'une couleur (vague arc-en-ciel) |
| `/lumiere alterner <cible> <couleur1> <couleur2> <ticks>` | Un sur deux en couleur 1, les autres en couleur 2, puis inversion |
| `/lumiere flash <cible> [ticks]` | Éclair blanc puis retour à la couleur |
| `/lumiere stop <cible>` | Arrête balayage, strobe et effets de groupe, garde la position |
| `/lumiere repos <cible> [ticks]` | Retour à la position de repos |
| `/lumiere liste`, `retirer <nom>`, `groupe <cible> <groupe>` | Gestion |

Couleurs : blanc, rouge, orange, jaune, vert, vert_fonce, cyan, bleu_clair, bleu, violet, magenta, rose.

Les commandes marchent depuis la console : le Séquenceur les appellera par `commande`.

## Réglages (`config.yml`)

Longueur et largeur des faisceaux (lyres et PAR), distance d'affichage.

Sans `/lumiere scene`, `viser` et `balayage` comptent le pan depuis chaque projecteur (+ = sa propre droite).

## Débattement des lyres

Comme une vraie lyre, une lyre **suspendue** va de -90° (droit vers le sol) à +20° (un peu au-dessus de l'horizontale) ; une lyre **posée**, de -20° à +90°. Une inclinaison hors de ces limites est ramenée à la limite.

## Néons et façade du DJ booth

Les lettres en néon (`neon_w`, `neon_o`, `neon_o_circ`, `neon_z`, `neon_r`, `neon_f`, `neon_grand_i`, `neon_grand_x`) et la façade LED du DJ booth s'enregistrent comme les autres projecteurs : `/lumiere ajouter <nom> [groupe]` en les visant. Ils n'ont pas de faisceau : le tube (ou la façade) prend la couleur et s'illumine. `allumer`, `eteindre`, `couleur`, `strobe`, `flash`, `chenillard`, `arcenciel`, `alterner` et `remplir` marchent dessus.

Exemple pour WÔZORFÔZ : enregistrer les 8 lettres dans le groupe `wozorfoz`, puis `/lumiere remplir wozorfoz 10` pour les allumer une à une (avec le repère `/lumiere scene` posé, l'ordre suit la lecture de gauche à droite vue du public).
