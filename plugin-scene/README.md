# WzScene : déplacer la scène du concert

WzScene déplace toute la scène en une fois :

- les blocs, avec WorldEdit, rotation comprise ;
- les entités : lyres, PAR, néons, décors, machines à effets, caméras ;
- les réglages de chaque plugin de l'Empire.

Les timelines du Séquenceur ne changent pas, puisqu'elles appellent les éléments par leur nom.

## Installation

- Le serveur a besoin de **WorldEdit** (ou FastAsyncWorldEdit).
- Mettre `wz-scene-x.y.z.jar` dans `plugins`.
- Mettre aussi à jour les plugins qui doivent suivre la scène :

| Plugin | Version minimale |
|---|---|
| WzLumieres | 1.6.0 |
| WzEclairage | 1.3.0 |
| WzPyro | 1.2.0 |
| WzEcrans | 1.2.0 |
| WzCamera | 1.2.0 |
| WzPublic | 1.1.0 |
| pv-addon-enceintes | 1.6.0 |

Un plugin absent est simplement ignoré.

## Déplacer la scène

1. Sélectionne **toute la scène** avec WorldEdit (`//wand`, `//pos1`, `//pos2`) : la structure, la fosse, les poutres, les décors et les enceintes.
2. Place-toi au **point de référence**, par exemple derrière la platine du DJ, en regardant vers le public. Puis tape `/scene ancre`.
3. Va au nouvel emplacement. Place-toi là où le DJ devra se tenir, en regardant vers le futur public. Puis tape `/scene apercu` : un contour orange montre où la scène atterrira, avec le nombre de blocs déjà présents qui seraient remplacés.
4. Tape `/scene deplacer`, puis `/scene confirmer`.
5. Rallume la scène (ambiance, lumières), puis vérifie un projecteur et un écran.

La rotation se déduit de ton regard, arrondi au quart de tour. Tu peux aussi l'imposer : `/scene deplacer 90`.

## Ce qui se passe pendant le déplacement

1. Les réglages de tous les plugins sont copiés dans `plugins/WzScene/sauvegardes/<date>/`.
2. Les lumières, les effets pyro et les enceintes de la scène sont arrêtés, et les cadres des écrans retirés.
3. Les blocs sont copiés, la scène d'origine est vidée, puis la copie est collée au nouvel endroit, tournée si besoin.
4. Les entités sont téléportées : elles gardent leur identifiant, donc les plugins les retrouvent. Les cadres et tableaux ordinaires sont recréés.
5. Chaque plugin recale ses positions et orientations :
   - les projecteurs et le repère de scène ;
   - les zones d'éclairage et les taches au sol ;
   - les appareils pyro ;
   - les écrans, qui sont reposés avec leur contenu ;
   - les plans caméra situés dans la scène ;
   - la zone de la fosse et le sens des vagues ;
   - les enceintes et la zone du micro de scène.
6. Les zones d'éclairage reprennent leur niveau, et les enceintes qui jouaient sont relancées.

## Options et retour en arrière

- **`sans-air`** (`/scene deplacer sans-air`) : les vides de la scène n'effacent pas ce qui se trouve déjà à l'arrivée.
- **`/scene annuler`** remet la scène à sa place et restaure les blocs qui se trouvaient à l'arrivée. Il ne fonctionne que pour le dernier déplacement, et seulement avant un redémarrage du serveur.
- Les **plans caméra hors de la sélection** ne bougent pas : inclus-les dans la sélection s'ils doivent suivre.

## Matériel posé en double (depuis la 1.1.0)

Avant la correction du datapack `wz_scene` du 22 décembre 2026, le matériel posé sur un tapis l'était deux fois. `/scene doublons` compte les éléments en trop, `/scene doublons retirer` les enlève en gardant ceux que WzLumieres et WzEclairage connaissent. À lancer sur place : seuls les tronçons chargés sont examinés.
