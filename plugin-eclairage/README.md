# WzEclairage — éclairage de scène

Plugin Paper 1.21.9 qui éclaire **réellement** la scène et le public avec des blocs de lumière invisibles, et passe d'une ambiance à l'autre avec des fondus.

## Pourquoi il est léger

- Une zone est une **grille** de blocs de lumière (un tous les 4 blocs par défaut), pas un bloc par case.
- Les blocs ne changent qu'au **changement de niveau** : un fondu de 0 à 15 fait 15 étapes, puis plus rien.
- Rien n'est jamais remplacé : seules les cases vides reçoivent un bloc de lumière ; au niveau 0, les blocs de lumière sont retirés.

## Créer une zone

1. Vole jusqu'à un coin de la zone, **à la hauteur où tu veux les lumières** (par exemple 3 ou 4 blocs au-dessus du sol de la scène), et tape `/eclairage pos1`.
2. Vole jusqu'au coin opposé et tape `/eclairage pos2`. Les lumières se placent à la hauteur la plus haute des deux positions.
3. `/eclairage zone creer scene` (ou `zone creer scene 3` pour une lumière tous les 3 blocs).
4. `/eclairage montrer scene` affiche les points en particules ; `/eclairage niveau scene 12` allume.

Exemples de zones : `scene` (le plateau), `fosse` (le public), `fond` (derrière l'écran).

## Projecteurs d'éclairage (wash, découpe, blinder, poursuite)

Les projecteurs posés avec `wz_scene` font une **tache de lumière** là où ils visent, et leur **optique s'illumine** quand ils sont allumés.

1. Vise le projecteur : `/eclairage projecteur ajouter face1 3 washs` (rayon de la tache 3 blocs, groupe `washs`).
2. Vise le sol qu'il doit éclairer : `/eclairage projecteur sol`.
3. `/eclairage niveau face1 14 20`, ou tout le groupe : `/eclairage niveau washs 14 20`.

Un projecteur se comporte comme une zone : niveaux, fondus, groupes, ambiances. Pour déplacer sa tache : `/eclairage projecteur sol face1` en visant le nouveau sol.

## Commandes (permission `wzeclairage.admin`, op par défaut)

| Commande | Effet |
| --- | --- |
| `/eclairage niveau <zone\|projecteur\|groupe\|tout> <0-15> [fondu_ticks]` | Change la lumière, avec un fondu (20 ticks = 1 s) |
| `/eclairage suivre <poursuite\|groupe> <joueur\|stop>` | La poursuite sur trépied accompagne le joueur : corps qui pivote, faisceau très léger, lumière sur lui (resource pack v162) |
| `/eclairage projecteur sol <nom>` | Déplace la tache au sol (en visant le nouveau sol) |
| `/eclairage projecteur rayon <nom> <1-8>` | Agrandit ou rétrécit la tache, au même endroit |
| `/eclairage projecteur supprimer <nom>` | Retire le projecteur et sa lumière (l'objet reste posé) |
| `/eclairage groupe <nom> <groupe>` (projecteurs aussi) | Change le groupe |
| `/eclairage flash <cible> [durée_ticks] [niveau] [descente_ticks]` | Coup de lumière, idéal pour les blinders : par défaut 15 pendant 3 ticks, puis retour au niveau d'avant en 8 ticks. Ex. `/eclairage flash blinders`, ou `/eclairage flash blinders 2 15 0` pour un claquement sec |
| `/eclairage groupe <nom> <groupe>` | Range une zone ou un projecteur dans un groupe (`-` pour aucun) |
| `/eclairage noir [fondu_ticks]` | Noir complet sur toutes les zones |
| `/eclairage ambiance enregistrer <nom>` | Retient les niveaux actuels de toutes les zones |
| `/eclairage ambiance <nom> [fondu_ticks]` | Rappelle une ambiance, avec un fondu |
| `/eclairage ambiance liste` / `supprimer <nom>` | Gestion des ambiances |
| `/eclairage liste` | Zones, niveaux, ambiances |
| `/eclairage zone supprimer <nom>` | Retire la zone et ses blocs de lumière |

Les commandes marchent depuis la console : le Séquenceur les appellera par `commande`.

## Exemple d'ambiances pour les 9 ans

```
/eclairage niveau scene 0
/eclairage niveau fosse 0
/eclairage ambiance enregistrer noir_attente

/eclairage niveau scene 12
/eclairage niveau fosse 3
/eclairage ambiance enregistrer discours

/eclairage niveau scene 15
/eclairage niveau fosse 15
/eclairage ambiance enregistrer final
```

Puis, pendant la soirée : `/eclairage ambiance discours 60` (fondu de 3 secondes).
