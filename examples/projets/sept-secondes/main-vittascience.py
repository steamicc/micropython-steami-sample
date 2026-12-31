"""Petit projet : sept secondes, pile, version en blocs.

Appuyer sur A, compter sept secondes dans sa tête, puis appuyer de nouveau : l'écran montre le temps
réel. Plus simple que `main.py`, qui garde aussi le meilleur essai.

Matériel : le bouton A et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import math
from steami import Buttons
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()

steami_screen.clear()
steami_screen.title('7 secondes')
steami_screen.text('A : partir', at='CENTER')
steami_screen.show()

while True:
    if steami_buttons.was_pressed('A'):
        debut = utime.ticks_ms()
        steami_screen.clear()
        steami_screen.text('Compte...', at='CENTER')
        steami_screen.subtitle('A : stop')
        steami_screen.show()
        while not steami_buttons.was_pressed('A'):
            utime.sleep_ms(5)
        duree = utime.ticks_diff(utime.ticks_ms(), debut) / 1000
        ecart = math.fabs(duree - 7)
        print('Temps : ' + str(duree) + ' s, écart : ' + str(ecart) + ' s')
        steami_screen.clear()
        if ecart < 0.005:
            steami_screen.title('Pile !')
        elif duree < 7:
            steami_screen.title('Trop court')
        else:
            steami_screen.title('Trop long')
        steami_screen.value(round(duree, 2), unit='s')
        steami_screen.subtitle('A : rejouer')
        steami_screen.show()
    utime.sleep_ms(20)
