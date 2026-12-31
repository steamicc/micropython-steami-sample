"""Petit projet : le jeu de la vie, version en blocs.

Écrit comme les blocs le régénèrent. Une grille de 12 cases sur 12, au lieu de 24 dans `main.py`. A
sème une nouvelle grille, B met en pause. Une case vit si elle a trois voisines, ou deux en étant
déjà vivante. La liste se referme sur elle-même : le bord droit touche le bord gauche une ligne
plus bas. L'écran est rond et la grille carrée : les cases des coins vivent aussi, mais hors de
l'écran.

Matériel : l'écran et les boutons A et B de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import math
import random
from steami import Buttons
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()


def semer():
    global vivantes
    vivantes = []
    for count in range(144):
        if random.randint(1, 10) <= 3:
            vivantes.append(1)
        else:
            vivantes.append(0)


def generation():
    global vivantes
    suivantes = []
    steami_screen.clear()
    for case in range(0, 144, 1):
        avant = vivantes[int((case - 13) % 144)] + (
            vivantes[int((case - 12) % 144)]
            + (vivantes[int((case - 11) % 144)] + vivantes[int((case - 1) % 144)])
        )
        apres = vivantes[int((case + 1) % 144)] + (
            vivantes[int((case + 11) % 144)]
            + (vivantes[int((case + 12) % 144)] + vivantes[int((case + 13) % 144)])
        )
        if avant + apres == 3 or avant + (apres + vivantes[int(case)]) == 3:
            suivantes.append(1)
        else:
            suivantes.append(0)
        if vivantes[int(case)] == 1:
            steami_screen.rect(
                steami_screen.u(4 + 10 * (case % 12)),
                steami_screen.u(4 + 10 * math.floor(case / 12)),
                steami_screen.u(9),
                steami_screen.u(9),
                color=(119, 255, 119),
                fill=True,
            )
    steami_screen.subtitle('Tour ' + str(numero))
    steami_screen.show()
    vivantes = suivantes


vivantes = []
numero = 0
pause = False
semer()
while True:
    if steami_buttons.was_pressed('A'):
        semer()
        numero = 0
    if steami_buttons.was_pressed('B'):
        pause = not pause
    if not pause:
        generation()
        numero = numero + 1
    utime.sleep_ms(50)
