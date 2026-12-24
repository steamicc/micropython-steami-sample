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
