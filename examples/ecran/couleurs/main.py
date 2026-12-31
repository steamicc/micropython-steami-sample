"""Écran : les couleurs.

Dessine une fois, puis s'arrête, neuf bandes de couleur : les huit couleurs nommées de
`steami_screen` et l'orange, qui n'a pas de constante.

Matériel : écran de la carte, aucun montage. Si l'écran ne démarre pas, la console série
(`mpremote`) écrit « Pas d'écran : » suivi de la cause, et rien n'est dessiné.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami_screen import BLUE, DARK, GRAY, GREEN, LIGHT, RED, WHITE, YELLOW

ORANGE = (255, 165, 0)  # une couleur de la palette de la V1c, sans constante
couleurs = [WHITE, LIGHT, GRAY, DARK, RED, GREEN, BLUE, YELLOW, ORANGE]

screen = Screen()


def dessiner():
    cx, cy = screen.center
    bande = screen.u(10)  # 10 pixels sur l'écran de 128, 18 sur celui de 240
    haut = cy - len(couleurs) * bande // 2

    screen.clear()
    for i, couleur in enumerate(couleurs):
        screen.rect(0, haut + i * bande, screen.width, bande, couleur, fill=True)
    screen.show()


if screen.begin():
    dessiner()
else:
    print("Pas d'écran :", screen.error())
