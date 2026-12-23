"""Petit projet : compter les étages, version en blocs.

Écrit comme les blocs le régénèrent. La pression baisse quand on monte, d'environ 1 hPa tous les
8,3 m. A fixe le départ. Un étage compte pour 3 m.

Matériel : le capteur de pression, l'écran et le bouton A de la carte. Aucun montage, toutes les
révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Buttons
from steami import Pressure
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()
steami_pressure = Pressure()


def mesurer():
    somme = 0
    for count in range(10):
        somme = somme + steami_pressure.read()
        utime.sleep_ms(50)
    return somme / 10


depart = mesurer()
while True:
    if steami_buttons.was_pressed('A'):
        depart = mesurer()
    hauteur = round((depart - mesurer()) * 8.3, 1)
    print('Hauteur : ' + str(hauteur) + ' m')
    steami_screen.clear()
    steami_screen.title('Étage ' + str(round(hauteur / 3)))
    steami_screen.value(hauteur, unit='m')
    steami_screen.subtitle('A : départ ici')
    steami_screen.show()
