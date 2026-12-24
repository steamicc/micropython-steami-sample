# Jeux Jacdac : essais sur carte du 2026-12-24

Branche d'essai, à ne pas fusionner. Carte V1c, firmware v0.82.0, bibliothèque `jacdac` installée par `mip`.

![Les quatre jeux](planche.jpg)

Les photos sont prises sans module Jacdac, programme arrêté, avec des mouvements simulés : curseur
aller-retour en 4 s, molette 1 cran toutes les 150 ms.

| Jeu | Version | Images/s | Pire image | Mémoire libre en jeu |
| --- | --- | --- | --- | --- |
| jacdac-pong | 92eaa03 | 40,6 | 71 ms | 66 768 octets |
| jacdac-pong-duel | 9e9b85b | 33,9 | 76 ms | 61 616 octets |
| jacdac-pong-rond, avec `arc()` | 6dffb80 | 2,0 | 562 ms | non relevée |
| jacdac-pong-rond, avec des carrés | d2fc585 | 15,5 | 109 ms | 66 896 octets |
| jacdac-pong-rond, bus démarré en premier | 9e9b85b + `get_bus()` | 13,4 | 149 ms | 61 376 octets |

`jacdac-pong-rond` s'arrête au démarrage dans la version 9e9b85b non modifiée : `MemoryError` (4 097 octets)
dans `get_bus()`, appelé après le calcul des places des arcs. Un appel à `get_bus()` juste après
l'import de `jacdac` supprime l'erreur.

Mesures de 6dffb80 : V1c avec huit modules ; les autres : V1c sans module. Pas essayé : une vraie
partie, avec les gestes des joueurs.

## Version 521a094 : pong des moitiés

![Consignes et pong des moitiés](planche-moities.jpg)

`jacdac-pong-rond`, `jacdac-pong-moities` et `jacdac-pong-duel` non modifiés démarrent et affichent leur
consigne, sans `MemoryError`. Mesures de 25 s sur une V1c avec huit modules, dont deux Slider :

| Jeu | Curseurs | Images/s | Pire image | Mémoire libre en jeu |
| --- | --- | --- | --- | --- |
| jacdac-pong-moities | vrais, immobiles | 33,9 | 88 ms | 59 744 octets |
| jacdac-pong-duel | vrais, immobiles | 29,0 | 76 ms | 60 256 octets |
| jacdac-pong-moities | simulés, aller-retour en 4 s | 13,1 | 168 ms | 59 456 octets |

Le petit trait au bord droit, après un point, vient de la bibliothèque : `Screen.circle(..., fill=True)`
peint le bord de l'écran quand le disque est entièrement dehors, à gauche ou à droite
(`disque-hors-ecran.jpg`).
