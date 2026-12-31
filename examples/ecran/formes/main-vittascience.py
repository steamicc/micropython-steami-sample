"""Écran : les formes, version en blocs.

Efface l'écran, puis dessine un cercle, un carré, une ligne horizontale et un triangle vide,
tous centrés. Les positions sont données dans le repère de 128 pixels de la page Blocs du wiki,
converties en pixels de l'écran par `screen.u()`. Le programme s'arrête après le dessin.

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
ecran.circle(ecran.u(64), ecran.u(64), ecran.u(40))
ecran.rect(ecran.u(34), ecran.u(34), ecran.u(60), ecran.u(60))
ecran.line(ecran.u(24), ecran.u(64), ecran.u(104), ecran.u(64))
ecran.show()
ecran.triangle(
    ecran.u(64), ecran.u(24), ecran.u(29), ecran.u(84), ecran.u(99), ecran.u(84), fill=False
)
ecran.show()
