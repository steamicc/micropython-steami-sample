"""Écran : le texte, version en blocs.

Efface l'écran, puis écrit « Bonjour » à gauche du centre, en x 40 et y 60 dans le repère de 128
pixels de la page Blocs du wiki. Le programme s'arrête après le dessin.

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
ecran.text('Bonjour', at=(ecran.u(40), ecran.u(60)))
ecran.show()
