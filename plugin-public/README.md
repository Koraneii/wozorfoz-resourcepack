# WzPublic — les bâtons lumineux du public

Chaque joueur présent dans la fosse porte un **bâton lumineux** au-dessus de la tête. Sa couleur suit le spectacle, comme les bracelets lumineux des grands concerts. Vue de la scène, la foule devient un écran de lumière.

Nécessite le resource pack de Wôzorfôz (modèle `baton_lumineux`).

## Commandes (`wzpublic.admin`, op par défaut)

| Commande | Effet |
| --- | --- |
| `/public distribuer` / `/public ramasser` | Donne un bâton (éteint) à chaque joueur de la fosse, puis le reprend à la fin |
| `/public allumer [couleur]` / `/public eteindre` | Allume ou éteint tous les bâtons |
| `/public couleur <couleur>` | Une couleur pour tous |
| `/public flash [ticks]` | Flash blanc (4 ticks par défaut) |
| `/public vague <c1> <c2> [ticks]` | Une bande de couleur c2 traverse le public sur fond c1 (un passage en `ticks`, 40 par défaut) |
| `/public alterner <c1> <c2> [ticks]` | Moitié gauche / moitié droite qui s'échangent |
| `/public arcenciel [ticks]` | Arc-en-ciel qui défile dans la largeur |
| `/public scintille [couleur]` | Les bâtons scintillent au hasard |
| `/public stop` | Arrête l'effet, garde la couleur |
| `/public zone pos1` / `pos2` | Coins de la fosse, à ta position |

Couleurs : blanc, rouge, orange, jaune, vert, cyan, bleu_clair, bleu, violet, magenta, rose, or.

Les joueurs qui ne veulent pas de bâton tapent **`/baton`** (et le reprennent de la même façon).

## Avec le Séquenceur

Toutes ces commandes se mettent dans une timeline, par exemple `public vague rouge blanc 22` sur un refrain.
