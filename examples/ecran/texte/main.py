"""Écran : le texte.

Écrit une fois, puis s'arrête, trois lignes centrées (deux à l'échelle 1, une à l'échelle 2),
un texte au nord et un au sud, puis écrit sur la console série le nombre de caractères par ligne.

Matériel : écran de la carte, aucun montage. Si l'écran ne démarre pas, la console série
(`mpremote`) écrit « Pas d'écran : » suivi de la cause, et rien n'est dessiné.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami_screen import GRAY, YELLOW

screen = Screen()


def dessiner():
    cx, cy = screen.center
    h1 = screen.text_height()  # 8 sur une V1a ou une V1b, 16 sur une V1c
    h2 = screen.text_height(2)  # la hauteur d'une ligne à l'échelle 2
    ecart = 2  # pixels entre deux lignes : la police 8x8 des V1a et V1b n'en laisse aucun

    # Trois lignes centrées : deux à l'échelle 1, une à l'échelle 2
    lignes = [('Lundi', 1), ('Été', 1), ('23°C', 2)]
    y = cy - (2 * h1 + h2 + 2 * ecart) // 2

    screen.clear()
    for ligne, echelle in lignes:
        largeur = screen.text_width(ligne, echelle)  # 8 pixels par caractère et par échelle
        screen.text(ligne, at=(cx - largeur // 2, y), scale=echelle)
        y += screen.text_height(echelle) + ecart
    screen.text('Nord', at='N', color=YELLOW)  # positions cardinales
    screen.text('Sud', at='S', color=GRAY)
    screen.show()
    print('Caractères par ligne :', screen.max_chars)


if screen.begin():
    dessiner()
else:
    print("Pas d'écran :", screen.error())
