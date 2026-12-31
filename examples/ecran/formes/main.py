"""Écran : les formes.

Dessine une fois, puis s'arrête, des formes placées à partir du centre et du rayon de l'écran :
bord du cercle, deux diamètres, un carré, un disque plein, un petit carré plein et un pixel.

Matériel : écran de la carte, aucun montage. Si l'écran ne démarre pas, la console série
(`mpremote`) écrit « Pas d'écran : » suivi de la cause, et rien n'est dessiné.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami_screen import BLUE, DARK, GREEN, WHITE, YELLOW

screen = Screen()


def dessiner():
    cx, cy = screen.center  # (64, 64) sur une V1a ou une V1b, (120, 120) sur une V1c
    r = screen.radius  # 64 ou 120

    screen.clear()
    screen.circle(cx, cy, r - 1, DARK)  # le bord de l'écran rond
    screen.line(cx - r, cy, cx + r, cy, GREEN)  # diamètre horizontal
    screen.line(cx, cy - r, cx, cy + r, GREEN)  # diamètre vertical
    screen.rect(cx - r // 2, cy - r // 2, r, r, BLUE)  # carré autour du centre
    screen.circle(cx, cy, r // 4, YELLOW, fill=True)  # disque plein au centre
    screen.rect(cx + r // 2, cy + r // 4, r // 4, r // 4, WHITE, fill=True)
    screen.pixel(cx - r // 2 - 4, cy - r // 2 - 4, WHITE)
    screen.show()


if screen.begin():
    dessiner()
else:
    print("Pas d'écran :", screen.error())
