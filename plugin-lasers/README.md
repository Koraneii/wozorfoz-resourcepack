# WzLasers — lasers de scène

Chaque laser projette plusieurs rayons fins (7 par défaut). Demande le resource pack v158 ou plus et le datapack `wz_scene` du 22 décembre 2026.

1. `/function wz_scene:objets` donne le **Laser de scène** (posé ou suspendu). Le poser face au public.
2. En le visant : `/laser ajouter laser1 lasers`
3. `/laser allumer lasers vert`

| Commande | Effet |
| --- | --- |
| `/laser allumer <cible> [couleur]` / `eteindre` / `couleur` | Cible : un nom, un groupe ou `tout` |
| `/laser eventail <cible> [ouverture] [inclinaison] [ticks]` | Éventail fixe |
| `/laser vague <cible> [ouverture] [amplitude] [ticks] [inclinaison]` | L'éventail ondule |
| `/laser balayage <cible> [ouverture] [amplitude] [ticks] [inclinaison]` | L'éventail va de gauche à droite |
| `/laser tunnel <cible> [ouverture] [ticks par tour] [inclinaison]` | Cône qui tourne |
| `/laser ciseaux <cible> [ouverture] [ticks] [inclinaison]` | S'ouvre et se referme |
| `/laser chenillard <cible> [ticks] [nb]` / `strobe <cible> [ticks]` / `stop` | Effets d'allumage |

Réglages dans `config.yml` : nombre de rayons, longueur, largeur, finesse des mouvements.
