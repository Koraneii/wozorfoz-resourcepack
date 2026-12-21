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

1. Mettre `wz-ecrans-1.0.2.jar` dans `plugins/`, redémarrer.
2. Déposer les visuels (PNG, JPG, GIF) dans `plugins/WzEcrans/visuels/`. Le nom du fichier sans extension devient le nom du visuel.
3. Taille idéale d'un visuel : largeur x 128 et hauteur x 128 pixels de l'écran (ex. 1920 x 1152 pour un écran de 15 x 9). Sinon il est redimensionné, avec un avertissement en console.

## Créer un écran

1. Retirer les anciens cadres (ImageFrame : `/imageframe delete <nom>`). `poser` supprime de toute façon les cadres déjà présents aux emplacements.
2. Viser **la face du mur** sur laquelle ira la carte **en haut à gauche** (vue depuis le public), puis :
   `/ecran definir <nom> <largeur> <hauteur>`
3. `/ecran poser <nom>` : pose les cadres lumineux invisibles et fixes.

## Commandes (permission `wzecrans.admin`, op par défaut)

| Commande | Effet |
| --- | --- |
| `/ecran afficher <écran> <visuel> [boucle\|unefois]` | Affiche un visuel, depuis sa première image. GIF en boucle par défaut |
| `/ecran noir <écran>` | Écran noir |
| `/ecran stop <écran>` | Fige l'animation sur l'image en cours |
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
