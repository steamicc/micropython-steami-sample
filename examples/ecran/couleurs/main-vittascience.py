"""Écran : les couleurs, version en blocs.

Dessine une fois, puis s'arrête, neuf bandes de couleur : les huit couleurs nommées de
`steami_screen` et l'orange, qui est un triplet (rouge, vert, bleu). Les positions sont données
dans le repère de 128 pixels de la page Blocs du wiki, converties en pixels de l'écran par
`screen.u()`. L'écran est d'abord effacé et affiché vide, puis les bandes
sont dessinées.

Matériel : écran de la carte, aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin garde la même place sur les deux écrans.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Screen
from steami_screen import BLUE, DARK, GRAY, GREEN, LIGHT, RED, WHITE, YELLOW

ecran = Screen()
ecran.begin()
ecran.clear()
ecran.show()

ORANGE = (255, 165, 0)
couleurs = [WHITE, LIGHT, GRAY, DARK, RED, GREEN, BLUE, YELLOW, ORANGE]

y = 19
for couleur in couleurs:
    ecran.rect(ecran.u(0), ecran.u(y), ecran.u(128), ecran.u(10), couleur, fill=True)
    y = y + 10
ecran.show()
