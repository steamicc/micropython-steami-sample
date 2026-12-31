"""Petit projet : un podomètre, version en blocs.

Compte les pas : chaque pas secoue un peu la carte, et la force mesurée dépasse 1,25 g. Le pas suivant
n'est compté qu'une fois la force revenue sous 1,1 g. MENU remet à zéro. Plus simple que `main.py`,
qui fête l'objectif de 100 pas.

Matériel : l'accéléromètre, le bouton MENU et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Accelerometer
from steami import Buttons
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_accelerometer = Accelerometer()
steami_buttons = Buttons()


def afficher(pas):
    steami_screen.clear()
    steami_screen.gauge(pas, 0, 100)
    steami_screen.value(pas, unit='pas')
    steami_screen.show()


pas = 0
pied_leve = False
afficher(pas)

while True:
    force = steami_accelerometer.strength()
    if force > 1.25 and not pied_leve:
        pied_leve = True
        pas = pas + 1
        print('Pas : ' + str(pas))
        afficher(pas)
        utime.sleep_ms(300)
    if force < 1.1:
        pied_leve = False
    if steami_buttons.was_pressed('MENU'):
        pas = 0
        afficher(pas)
    utime.sleep_ms(20)
