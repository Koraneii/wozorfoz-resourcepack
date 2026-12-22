# WzSéquenceur — le chef d'orchestre du concert

Plugin Paper 1.21.9 qui lance la musique (pv-addon-enceintes) et exécute, au bon moment, les commandes d'une timeline : WzLumières, WzÉclairage, WzÉcrans, WzPyro, ou n'importe quelle commande serveur.

Les timelines se préparent dans l'**éditeur web** (page « Éditeur de timeline »), en écoutant le morceau. L'éditeur produit le fichier `.yml` à déposer ici.

## Installation

1. Télécharger `wz-sequenceur-x.y.z.jar` (release **plugin-sequenceur**) dans `plugins/`, redémarrer.
2. Déposer les timelines dans `plugins/WzSequenceur/timelines/`, puis `/seq reload`.

## Timeline

```yaml
morceau: hymne-9-ans
enceinte: scene          # enceinte pv-addon-enceintes à lancer au départ
offset: 0                # ms, s'ajoute au décalage global
duree: "3:42.00"
actions:
  - t: "0:00.00"
    commande: "lumiere eteindre tout"
  - t: "0:12.50"
    commandes:
      - "lumiere allumer lyres rouge"
      - "eclairage flash blinders"
  - t: "1:03.00"
    groupe: salve-finale
```

### Enchaîner deux morceaux (depuis la 1.1.0, avec pv-addon-enceintes 1.7.0)

```yaml
piste: "local://boom-evil.mp3"   # ou le numéro du morceau dans la playlist de l'enceinte
enchainer: "3:23.50"             # dans une setlist, le morceau suivant démarre à cet instant
fondu: 2.5                       # secondes de fondu de sortie à partir de là
```

Le morceau suivant est chargé en silence pendant le premier, il part donc sans délai. Sans `enchainer`, le morceau va au bout, puis la `pause` de la setlist s'applique. Avec `piste`, `/seq play <morceau> 1:20` démarre aussi la musique à 1:20.

`/seq play boom-evil+demons-shot 3:05` enchaîne deux morceaux sans setlist, à partir de 3:05 du premier : pratique pour répéter une transition.

Temps : `m:ss.cc`, `ss.cc` ou en ticks (`250t`). Une erreur (temps mal écrit, groupe inconnu) est signalée au chargement avec le numéro de l'action, sans bloquer les autres timelines.

## Commandes (`sequenceur.regie`, op par défaut)

| Commande | Effet |
| --- | --- |
| `/seq play <morceau\|setlist> [depuis]` | Lance musique et effets. Avec `depuis` (ex. `1:20`), joue les effets à partir de cet instant, sans musique si la timeline n'a pas de `piste` |
| `/seq prepare <morceau\|setlist\|a+b>` | Charge la musique d'avance : le `play` suivant part sans attendre |
| `/seq rehearse <morceau> [depuis]` | Répétition sans musique, temps affiché en barre d'action |
| `/seq pause` / `/seq resume` | Pause et reprise (la musique s'arrête à la pause et ne reprend pas en cours de morceau) |
| `/seq stop` | Arrêt d'urgence : coupe la musique et lance les commandes `arret` de `config.yml` |
| `/seq next` | Morceau suivant de la setlist |
| `/seq seek <m:ss>` | Saute à un instant (sans musique) |
| `/seq offset [ms]` | Décalage global, à chaud (+ = effets plus tard) |
| `/seq list` / `/seq reload` | Liste ; recharge (`sequenceur.admin`) |

Les commandes marchent depuis la console et les blocs de commande : un bloc de commande `seq play concert-9-ans` derrière un bouton sert de pupitre.

## Lyres placées dans le noir (depuis la 1.2.0, avec WzLumieres 1.8.0)

Quand un groupe de lyres s'éteint puis se rallume avec un nouveau mouvement (`viser`, `eventail`, `balayage`), le séquenceur le déplace tout seul pendant le noir : les faisceaux apparaissent déjà au bon endroit. Rien à écrire dans la timeline. Pour garder un mouvement visible au rallumage, donner une position de départ pendant le noir (`lumiere viser lyres 0 0 0`) : elle est respectée.

## Fiabilité

- Le temps suit l'horloge réelle, comme la musique chez les joueurs, et il est recalculé depuis le départ à chaque tick : aucune dérive.
- Si le serveur ralentit, les actions en retard partent dès que possible, dans l'ordre ; les feux d'artifice et confettis en retard de plus d'une seconde sont sautés.
- `max-actions-par-tick` évite les pics sur les salves.
- Chaque show écrit un journal dans `plugins/WzSequenceur/journal/` : départ, retards de plus de 100 ms, actions sautées.
