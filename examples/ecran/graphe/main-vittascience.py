"""Écran : le graphe, version en blocs.

Efface l'écran, écrit le titre « Graphe » et trace la courbe de la liste fixe 10, 20, 15, 30, 25,
40 entre 0 et 50. Le programme s'arrête après le dessin.

Matériel : écran de la carte, aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin garde la même place sur les deux écrans.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Screen

ecran = Screen()
ecran.begin()

ecran.clear()
ecran.title('Graphe')
ecran.graph([10, 20, 15, 30, 25, 40], 0, 50)
ecran.show()
