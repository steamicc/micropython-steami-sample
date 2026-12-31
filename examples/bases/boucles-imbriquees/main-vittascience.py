"""Bases de Python : une boucle dans une boucle, version en blocs.

Écrit comme les blocs le régénèrent. Dessine un damier de 8 cases sur 8. Les coordonnées sont en
128e de la largeur de l'écran : une case mesure 16.

Matériel : l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Screen

steami_screen = Screen()
steami_screen.begin()

steami_screen.clear()
for ligne in range(0, 8, 1):
    for colonne in range(0, 8, 1):
        if (ligne + colonne) % 2 == 0:
            steami_screen.rect(
                steami_screen.u(16 * colonne),
                steami_screen.u(16 * ligne),
                steami_screen.u(16),
                steami_screen.u(16),
                color=(255, 255, 85),
                fill=True,
            )
        else:
            steami_screen.rect(
                steami_screen.u(16 * colonne),
                steami_screen.u(16 * ligne),
                steami_screen.u(16),
                steami_screen.u(16),
                color=(85, 85, 255),
                fill=True,
            )
steami_screen.show()
print('64 cases')
