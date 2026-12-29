# WzFacade

Éclairage d'un bâtiment et de ses abords : spots encastrés dans le sol, lumière sur les murs, lampadaires et bassins réglables, avec fondu.

1. Mettre à jour le resource pack (`/wzmaj`), mettre le `.jar` dans `plugins`, redémarrer.
2. Devant l'entrée du hall des événements : `/facade hall`. Le plugin reconnaît la rosace et installe tout, parvis compris.
3. Tout s'allume la nuit. `/facade eteindre parvis 5` éteint le parvis en 5 secondes, `/facade auto` rend tout à la nuit (utilisable dans le séquenceur).

Groupes : `facade`, `coupole`, `lampadaires`, `bassins`, `allee`, `arbres` ; `parvis` réunit les quatre derniers, `tout` les réunit tous.

Autres bâtiments : `/facade ajouter <nom> [groupe]` en regardant le mur ; `/facade viser <nom>` pour changer la visée.

Rien n'est écrit dans le monde : les spots ne sont pas enregistrés et les lumières sont de faux blocs envoyés à chaque joueur. Enlever le plugin enlève tout.
