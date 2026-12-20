"""Fiche I-Novmicro : afficher un thermomètre très lisible, version en blocs Vittascience.

D'après la fiche Afficher un thermomètre très lisible du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : dessine la jauge puis la
valeur de température et le message de confort toutes les 500 ms. Sur la révision V1c, la carte
chauffe et indique environ 4,7 °C de plus que l'air ambiant. L'écran est effacé à l'arrêt (Ctrl-C).

Matériel : le capteur de température et l'écran de la carte, sur toutes les révisions. Aucun
montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami import Temperature
import utime

steami_screen = Screen()
steami_screen.begin()
steami_temperature = Temperature()

TEMP_MIN = 0
TEMP_MAX = 50


def confort(t):
    if t < 16:
        return 'Trop froid !'
    if t < 20:
        return 'Un peu frais'
    if t <= 26:
        return 'Confortable'
    if t <= 30:
        return 'Un peu chaud'
    return 'Trop chaud !'


try:
    while True:
        temperature = steami_temperature.read()
        steami_screen.clear()
        steami_screen.gauge(temperature, 0, 50)
        steami_screen.value(round(temperature, 1), unit='°C', label='Température')
        steami_screen.subtitle(confort(temperature))
        steami_screen.show()
        utime.sleep_ms(500)
finally:
    steami_screen.clear()
    steami_screen.show()
