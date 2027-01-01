"""Wendigos de la forêt « perdus » : un wendigo resté dans un chunk déchargé au redémarrage échappe au nettoyage
du load, puis réapparaît figé quand un joueur revient. Chaque wendigo porte le numéro de session du serveur ;
ceux d'une session précédente sont supprimés dès qu'ils sont chargés (leur squelette part avec eux). Relançable."""
import sys
F = sys.argv[1] + "/data/wz_nature/function/"
def lire(f): return open(F + f + ".mcfunction").read()
def ecrire(f, s): open(F + f + ".mcfunction", "w").write(s)

L = "scoreboard players operation @e[type=item_display,tag=wz_nat_wneuf] wz_nat_ws = #session wz_nat\n"
for f in ("wendigo_apparaitre", "wendigo_poser_derriere"):
    s = lire(f)
    if L not in s:
        i = s.index("scoreboard players operation @e[type=item_display,tag=wz_nat_wneuf] wz_nat_wid")
        s = s[:i] + L + s[i:]
        ecrire(f, s)
s = lire("load")
if "#session" not in s:
    s += ("# numéro de session : les wendigos de la forêt d'avant le redémarrage seront supprimés dès leur chargement\n"
          "scoreboard objectives add wz_nat_ws dummy\nscoreboard players add #session wz_nat 1\n")
    ecrire("load", s)
s = lire("boucle")
if "wz_nat_ws" not in s:
    s += ("# wendigos d'une session précédente (chunk déchargé au redémarrage) : supprimés, leur squelette suit\n"
          "execute as @e[type=item_display,tag=wz_nat_wendigo] unless score @s wz_nat_ws = #session wz_nat run kill @s\n"
          "execute as @e[type=item_display,tag=wz_nat_wyeux] unless score @s wz_nat_ws = #session wz_nat run kill @s\n")
    ecrire("boucle", s)
print("session ok")
