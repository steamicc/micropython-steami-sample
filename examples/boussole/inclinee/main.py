"""Boussole : carte tenue inclinée.

Affiche deux fois par seconde le cap à plat (`heading()`) et le cap compensé de l'inclinaison
(`heading_tilt_compensated()`), en degrés de 0 à moins de 360 (0 : le haut de l'écran vers le
nord). Un appui sur MENU lance une calibration de 12 secondes : tourner lentement la carte dans
tous les sens, puis la pencher sans la tourner. Boucle sans fin : Ctrl-C pour arrêter.

Matériel : le magnétomètre LIS2MDL (I2C, `0x1E`) et l'accéléromètre ISM330DL (I2C, `0x6B`) de la
carte, et le bouton MENU ; aucun montage. Même programme sur toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

import math
from time import sleep_ms

from steami import Buttons, Compass

boussole = Compass()
boutons = Buttons()


def degres(cap):
    return 'nan' if math.isnan(cap) else '{} °'.format(round(cap) % 360)


if boussole.begin():
    print('Boussole prête. MENU pour calibrer (12 s).')
else:
    print('Pas de boussole :', boussole.error())
boutons.begin()

while True:
    if boutons.was_pressed('MENU'):
        print('Calibration : tourner lentement la carte dans tous les sens...')
        if boussole.calibrate(12):
            print('Calibration terminée. Pencher la carte sans la tourner.')
        else:
            print("Un axe n'a pas assez tourné : MENU pour recommencer.")
    a_plat = boussole.heading()
    compense = boussole.heading_tilt_compensated()
    print('à plat :', degres(a_plat), '  compensé :', degres(compense))
    sleep_ms(500)
