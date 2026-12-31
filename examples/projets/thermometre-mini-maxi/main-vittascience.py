"""Petit projet : un thermomètre mini-maxi, version en blocs.

Écrit comme les blocs le régénèrent. Garde la température la plus basse et la plus haute depuis le
départ. A les ramène à la mesure du moment. Avec des nombres, sans le cadran de `main.py`.
`temperature > -100` est faux quand le capteur ne répond pas.

Matériel : le capteur de température, l'écran et le bouton A de la carte. Aucun montage, toutes les
révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Buttons
from steami import Screen
from steami import Temperature
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()
steami_temperature = Temperature()

mini = 100
maxi = -100
while True:
    temperature = steami_temperature.read()
    steami_screen.clear()
    steami_screen.title('Mini-maxi')
    if temperature > -100:
        if steami_buttons.was_pressed('A'):
            mini = temperature
            maxi = temperature
        if temperature < mini:
            mini = temperature
        if temperature > maxi:
            maxi = temperature
        print('Mini ' + str(round(mini, 1)) + ', maxi ' + str(round(maxi, 1)))
        steami_screen.value(round(temperature, 1), unit='C')
        steami_screen.subtitle(str(round(mini, 1)) + ' / ' + str(round(maxi, 1)))
    else:
        steami_screen.text('Pas de mesure', at='CENTER')
    steami_screen.show()
    utime.sleep_ms(500)
