"""Environnement : météo, version en blocs Vittascience.

Affiche sur l'écran la température (°C, une décimale) sous le titre `Météo`, avec une barre
d'humidité sur 100, et écrit dans la console la température, l'humidité et la pression toutes les
2 secondes. Boucle sans fin : Ctrl-C pour arrêter.

C'est le programme en blocs de la page Température, humidité, pression du wiki, écrit comme les
blocs le régénèrent ; `main.py` est la version complète, sans écran.

Matériel : les capteurs et l'écran de la carte, aucun montage. V1c : le BME280 (`0x76`). V1a et
V1b : le WSEN-HIDS (`0x5F`) pour la température et l'humidité, le WSEN-PADS (`0x5D`) pour la
pression.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami import Temperature
from steami import Humidity
from steami import Pressure
import utime

steami_screen = Screen()
steami_screen.begin()
steami_temperature = Temperature()
steami_humidity = Humidity()
steami_pressure = Pressure()

while True:
    steami_screen.clear()
    steami_screen.title('Météo')
    steami_screen.value(round(steami_temperature.read(), 1), unit='°C')
    steami_screen.bar(steami_humidity.read(), 100)
    steami_screen.show()
    print(str(steami_temperature.read()))
    print(str(steami_humidity.read()))
    print(str(steami_pressure.read()))
    utime.sleep(2)
