# Resource pack de l'Empire Consulaire de Wôzorfôz

Resource pack serveur (Minecraft Java 1.21.9) : objets cérémoniels et uniforme de la Garde.

![Aperçu des objets](apercu.png)

![Aperçu des tenues](apercu_tenues.png)

![Aperçu du fusil](apercu_fusil.png)

![Aperçu des platines de régie](apercu_regie.png)

![Aperçu des barrières](apercu_barrieres.png)

![Aperçu du pupitre](apercu_pupitre.png)

![Aperçu du lutrin de discours](apercu_lutrin.png)

![Aperçu de l'étendard](apercu_etendard.png)

![Aperçu du matériel de scène](apercu_scene.png)

![Aperçu des poutres](apercu_poutres.png)

![Aperçu des projecteurs d'éclairage](apercu_projecteurs.png)

## Contenu

| Objet | Modèle | Porté sur |
| --- | --- | --- |
| Couronne Consulaire | 3D (`wozorfoz:couronne`) | Tête |
| Sceptre Consulaire | 3D (`wozorfoz:sceptre`) | Main |
| Fusil de la Garde | 3D (`wozorfoz:fusil`) | Main |
| Cordon d'honneur, barrière de sécurité | 3D (`wozorfoz:cordon`, `wozorfoz:barriere`), posés par le datapack | Affichage + bloc barrière |
| Pupitre d'activation (`wozorfoz:pupitre`) et gros bouton rouge (remplace le bouton en pierre noire polie) | 3D | Bloc conducteur + affichage |
| Lutrin de discours (`wozorfoz:lutrin`), posé sur un lutrin précis par le datapack | 3D | Affichage autour du lutrin |
| Étendard de l'Empire (`wozorfoz:etendard`), drapeau d'origine | 3D, environ 3 blocs | Affichage + bloc barrière |
| Blocs de commande → platines de régie | Modèle de bloc (voyant orange : impulsion, vert : chaîne, violet : répétition ; voyant rouge : conditionnel) | Bloc |
| Manteau Consulaire : haut et pans | Texture d'équipement (`wozorfoz:manteau`) : velours ombré, plis, hermine, broderie de l'engrenage dans le dos | Torse, jambes |
| Uniforme de la Garde : casque, gilet tactique, treillis, bottes | Texture d'équipement (`wozorfoz:uniforme`) : camouflage olive, poches, brassard impérial | Tête, torse, jambes, pieds |

| Matériel de scène du concert : line array (2 × 13 blocs), caisson de basses, retour, lyre asservie (posée ou suspendue, tête séparée pour l'animation), PAR LED (posé ou suspendu), barre LED, machine à fumée, lance-flammes, canon à CO2, flight case, régie DJ, poutre alu (tronçons de 1, 4 et 8 blocs, pied vertical, cube d'angle), projecteurs d'éclairage (wash, découpe, blinder, posés ou suspendus, et poursuite ; optique séparée, allumée par WzEclairage) | 3D (`wozorfoz:item/scene/…`), posés par le datapack `wz_scene` (généré par `sources/gen_scene.py`) | Affichage + bloc barrière |

Les vitrines du musée (`wozorfoz:vitrine_objet`, `wozorfoz:vitrine_armure`) se posent avec le datapack `wz_vitrine` (généré par `sources/gen_vitrines.py`) : `/function wz_vitrine:boite`, aide : `/function wz_vitrine:aide`.

Les collections du musée (pièces d'Historia et d'Imperia) se donnent avec le datapack `wz_musee`, en boîtes de Shulker : `/function wz_musee:tout`, ou une seule section : `armes`, `armures`, `tresors`, `drapeaux`, `tetes`, `ville`, `tetes_ville`. Les pièces retrouvées sont à part : `/function wz_musee:trouvailles`.

Les maquettes des cités d'Imperia (Cayman, Skyrønk, Chumyngrad, Saint-Vivien, Historia) sont des modèles `wzmaquettes:imperia_…`, posés dans le musée par schematic.

Les statues des souverains (Voctorus, Hapøléon Ier, Koraneii IV, Hapøléon V) sont des modèles `wzstatues:…_corps` et `wzstatues:…_tete`, posés par paire par schematic.

Les grandes portes (modèles `wzportes:…`) sont animées par le datapack `wz_portes` : clic droit pour ouvrir ou fermer, `/function wz_portes:ouvrir_tout`, `/function wz_portes:fermer_tout`, portes de service : `/function wz_portes:ouvrir_soubassement`, `/function wz_portes:fermer_soubassement`, aide : `/function wz_portes:aide`. Elles se posent par schematic.

Le matériel de scène se donne avec `/function wz_scene:objets` : une boîte de Shulker par catégorie. Une seule boîte : `/function wz_scene:boite_lumieres` (ou `eclairage`, `pyro`, `son`, `structure`, `neons`). Un seul objet : `/function wz_scene:donner/<objet>`. Aide : `/function wz_scene:aide`.

Les objets se donnent avec le datapack `wz_drapeau` :
`/function wz_drapeau:objets_consulaires` et `/function wz_drapeau:objets_uniforme`.

## Installation sur le serveur

Chaque modification poussée sur `main` dans le dossier `pack/` crée automatiquement une nouvelle version (onglet *Releases*).

Dans `server.properties` :

```properties
resource-pack=https://github.com/Koraneii/wozorfoz-resourcepack/releases/latest/download/wozorfoz_resourcepack.zip
require-resource-pack=true
```

Ce lien pointe toujours vers la dernière version. Si vous renseignez aussi `resource-pack-sha1`, recopiez le SHA-1 indiqué dans la release à chaque nouvelle version (sinon les joueurs gardent l'ancienne en cache). Laisser `resource-pack-sha1` vide est plus simple : le pack est alors retéléchargé à chaque connexion (il est léger).

## Structure

```
pack/
├── pack.mcmeta, pack.png
└── assets/wozorfoz/
    ├── items/                       définitions d'objets (1.21.4+)
    ├── models/item/                 couronne et sceptre 3D, icônes
    ├── equipment/                   uniforme et manteau
    └── textures/
        ├── item/                    palette des modèles 3D, icônes
        └── entity/equipment/        textures portées (64×32)
```

Les modèles 3D utilisent une palette de couleurs (`textures/item/palette.png`) : chaque face pointe vers une case de couleur.

## Crédits sonores

Le carillon (50 s) et la cloche du couronnement sont montés à partir de vrais enregistrements de cloches :
- Cloches de l'église Saint-Samson d'Aunay-sur-Odon (vidéo « Les Cloches Normandes ») : petite cloche, grosse cloche, bourdon.
- Cloches de l'église Saint-François de Vareilles (Saint-Pierre-le-Vieux) : pleine volée en fond.
- « Old church bell » (freesound, communauté) et une vidéo de cloche au soleil couchant : timbres des cloches intermédiaires.
