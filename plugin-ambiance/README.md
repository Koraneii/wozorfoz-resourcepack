# WzAmbiance — jauge d'ambiance

`/ambiance lancer [secondes]` : les joueurs de la fosse (zone de WzPublic) remplissent la jauge en sautant. Pleine, elle lance les commandes `reussite` ; sinon, à la fin du temps, celles de `echec`.

- L'effort par personne reste le même quel que soit le nombre de présents (`sauts-par-joueur`).
- La jauge s'affiche en haut de l'écran et sur les écrans latéraux (visuels `jauge-00` à `jauge-10`, dossier `concert/jauge` du dépôt). Les bâtons changent de couleur avec elle.
- Pendant la jauge, éviter les changements d'écrans latéraux et de bâtons dans la timeline : la dernière commande reçue l'emporte.
