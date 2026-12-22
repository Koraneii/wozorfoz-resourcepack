# WzEcrans — écrans de scène

Plugin Paper 1.21.9 qui affiche des images et des GIF sur des murs de cartes, pensé pour être le plus léger possible pendant un show.

## Pourquoi il est léger

- **Tout est préparé au démarrage** (ou avec `/ecran recharger`) : les visuels sont convertis une seule fois, dans un fil séparé. Pendant le show, aucune conversion.
- **Seuls les changements sont envoyés** : pour une animation, chaque image n'envoie que les rectangles de pixels qui ont changé. Un aplat qui ne bouge pas ne coûte rien.
- **Rien dans le monde** : les cartes n'existent pas côté serveur (numéros réservés à partir de 1 900 000). Pas de fichiers `map_*.dat`, pas de mise à jour automatique du serveur.
- **Une seule tâche par tick**, qui ne travaille que si une animation est en cours. La portée des joueurs est vérifiée une fois par seconde.
- **Un joueur qui arrive** reçoit l'image en cours en une fois, puis seulement les changements.
- **Au redémarrage**, chaque écran reprend tout seul ce qu'il affichait (visuel ou noir), dès que les visuels sont prêts.

## Installation

1. Mettre `wz-ecrans-x.y.z.jar` dans `plugins/`, redémarrer.
2. Déposer les visuels (PNG, JPG, GIF) dans `plugins/WzEcrans/visuels/`. Le nom du fichier sans extension devient le nom du visuel.
3. Taille idéale d'un visuel : largeur x 128 et hauteur x 128 pixels de l'écran (ex. 1920 x 1152 pour un écran de 15 x 9). Sinon il est redimensionné, avec un avertissement en console.

## Créer un écran

1. Retirer les anciens cadres (ImageFrame : `/imageframe delete <nom>`). `poser` supprime de toute façon les cadres déjà présents aux emplacements.
2. Viser **la face du mur** sur laquelle ira la carte **en haut à gauche** (vue depuis le public), puis :
   `/ecran definir <nom> <largeur> <hauteur>`
3. `/ecran poser <nom>` : pose les cadres lumineux invisibles et fixes.

## Au sol et au plafond (depuis la 1.3.0)

Un écran peut aussi être posé à plat, par exemple pour les sols et plafonds d'une exposition. Les commandes d'affichage sont les mêmes.

1. Viser un coin de la surface, puis `/ecran coin 1`. Viser le coin opposé, puis `/ecran coin 2` (jusqu'à 32 blocs). L'ordre n'a pas d'importance.
2. Se tourner dans le sens de lecture voulu, puis `/ecran definir <nom>`. Le chat donne la taille et l'image idéale en pixels.
3. `/ecran poser <nom>`, puis `/ecran afficher <nom> <visuel>`.

- **Sens de l'image** : au sol, le haut de l'image est devant toi. Au plafond, il est derrière toi : c'est le haut de ta vue quand tu lèves la tête en avançant. Le visuel `00-sens` (dossier `ecrans` du dépôt) permet de vérifier.
- **`mat`** : `/ecran definir <nom> mat` pose des cadres ordinaires, éclairés par la salle. Sans `mat`, l'image brille même dans le noir. Pour un vrai sol, préférer `mat` ; pour un ciel ou une verrière, le mode lumineux.
- Les deux coins marchent aussi pour un mur.
- 1024 cartes au maximum par écran, soit 32 x 32 blocs. Au-delà, couper en plusieurs écrans.
- On marche normalement sur un écran au sol. Il occupe le bloc d'air au-dessus du sol : pas de tapis ni de dalle à cet endroit.
- Une image fixe ne coûte plus rien au serveur une fois affichée. Côté joueur, chaque carte reste un cadre à dessiner : éviter d'animer un sol et un plafond entiers.

## Plusieurs salles

- `/ecran portee <écran> <blocs>` règle la distance, depuis son centre, à laquelle un écran est envoyé. Un sol ou un plafond reçoit d'office une portée limitée à sa salle ; un mur garde `distance-envoi`. 0 revient à la valeur générale.
- Les cartes sont envoyées petit à petit (`tuiles-par-tick`). Un joueur qui revient dans une salle inchangée ne reçoit rien à nouveau.
- Au chargement, chaque visuel n'est préparé que pour les écrans de mêmes proportions. Sur un autre écran il s'affiche aussi, après un court délai la première fois.

## Commandes (permission `wzecrans.admin`, op par défaut)

| Commande | Effet |
| --- | --- |
| `/ecran afficher <écran> <visuel> [boucle\|unefois]` | Affiche un visuel, depuis sa première image. GIF en boucle par défaut |
| `/ecran noir <écran>` | Écran noir |
| `/ecran stop <écran>` | Fige l'animation sur l'image en cours |
| `/ecran coin <1\|2>` | Retient un coin de la surface visée, pour `/ecran definir <nom> [mat]` |
| `/ecran portee <écran> <blocs>` | Distance d'envoi propre à cet écran |
| `/ecran liste` | Écrans, visuel en cours, nombre de spectateurs, visuels disponibles |
| `/ecran recharger` | Relit le dossier `visuels` et prépare tout à nouveau |
| `/ecran retirer <écran>` | Enlève les cadres de l'écran |
| `/ecran supprimer <écran>` | Oublie la définition de l'écran |

Les commandes marchent depuis la console : le Séquenceur les appellera par `commande`.

## Réglages (`config.yml`)

- `distance-envoi` (128) : distance en blocs sous laquelle un joueur reçoit les images.
- `premier-id-carte` (1900000) : premier numéro de carte réservé.

Penser aussi à `spigot.yml` → `entity-tracking-range` → `misc: 128`, sinon les cadres ne sont pas visibles au-delà de 32 blocs.

## Texte et compte à rebours

| Commande | Effet |
| --- | --- |
| `/ecran texte <écran> <fond> <encre> <texte>` | Affiche un texte en aplats, centré et ajusté à l'écran. La barre verticale passe à la ligne ; avec plusieurs lignes, la première est plus grande. Ex. `/ecran texte centre noir or Frozen Ier|Co-Consul de Wôzorfôz` |
| `/ecran decompte <écran> <m:ss> [fond] [encre] [titre]` | Compte à rebours mis à jour chaque seconde (seuls les chiffres qui changent sont envoyés). Ex. `/ecran decompte centre 5:00 noir rouge Le concert commence dans` |
| `/ecran decompte <écran> stop` | Arrête le compte à rebours (il s'arrête aussi tout seul à 0:00, ou dès qu'on affiche autre chose) |

Couleurs : noir, blanc, rouge, orange, jaune, or, vert, cyan, bleu, bleu_nuit, violet, magenta, rose.
