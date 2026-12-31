"""Petit projet : un dé à secouer, version en blocs.

Secouer la carte lance le dé : des faces défilent, puis la dernière reste. Plus simple que `main.py`,
qui a aussi deux dés et des bâtons. Quatre conditions suffisent pour dessiner les six faces : le point
du centre pour un nombre impair, puis deux coins, les deux autres, et les deux côtés pour le 6.

Matériel : l'accéléromètre et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import random
from steami import Accelerometer
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_accelerometer = Accelerometer()


def dessiner(face):
    steami_screen.clear()
    steami_screen.title('Dé')
    if face % 2 == 1:
        steami_screen.circle(
            steami_screen.u(64), steami_screen.u(68), steami_screen.u(9), fill=True
        )
    if face > 1:
        steami_screen.circle(
            steami_screen.u(40), steami_screen.u(44), steami_screen.u(9), fill=True
        )
        steami_screen.circle(
            steami_screen.u(88), steami_screen.u(92), steami_screen.u(9), fill=True
        )
    if face > 3:
        steami_screen.circle(
            steami_screen.u(88), steami_screen.u(44), steami_screen.u(9), fill=True
        )
        steami_screen.circle(
            steami_screen.u(40), steami_screen.u(92), steami_screen.u(9), fill=True
        )
    if face == 6:
        steami_screen.circle(
            steami_screen.u(40), steami_screen.u(68), steami_screen.u(9), fill=True
        )
        steami_screen.circle(
            steami_screen.u(88), steami_screen.u(68), steami_screen.u(9), fill=True
        )
    steami_screen.show()


dessiner(1)
print('Secouer la carte')

while True:
    if steami_accelerometer.is_shaken():
        for i in range(0, 8, 1):
            face = random.randint(1, 6)
            dessiner(face)
            utime.sleep_ms(30 * i)
        print('Lancer : ' + str(face))
    utime.sleep_ms(20)
