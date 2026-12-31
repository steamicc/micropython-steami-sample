"""Petit projet : un visage pour le confort (variante pour les blocs Vittascience).

Même programme que `main.py`, écrit avec les seuls blocs de l'éditeur Vittascience : l'écart de
4,7 °C dû à la chauffe de la carte est écrit dans les deux calculs, au lieu d'une constante, et les
dessins sont écrits en entier, au lieu d'une fonction. Le visage garde sa couleur jaune, et la
console écrit la même ligne que le bas de l'écran. `temperature > -100` est faux quand le capteur ne
répond pas.

Matériel : les capteurs de température et d'humidité et l'écran de la carte, sur toutes les
révisions. Sur V1a et V1b, installer le pilote du capteur comme pour `main.py`.

Firmware STeaMi MicroPython v0.89.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Humidity
from steami import Screen
from steami import Temperature
import utime

steami_screen = Screen()
steami_screen.begin()
steami_humidity = Humidity()
steami_temperature = Temperature()

while True:
    temperature = steami_temperature.read() - 4.7
    humidite = steami_humidity.read() * 1.33
    steami_screen.clear()
    if temperature > -100 and humidite >= 0:
        if temperature > 30:
            steami_screen.title('CHAUD')
            steami_screen.face('angry', compact=True)
        elif temperature < 15:
            steami_screen.title('FROID')
            steami_screen.face('sad', compact=True)
        elif humidite > 75:
            steami_screen.title('HUMIDE')
            steami_screen.face('angry', compact=True)
        elif humidite < 25:
            steami_screen.title('SEC')
            steami_screen.face('sad', compact=True)
        elif temperature < 18 or temperature > 26:
            steami_screen.title('CORRECT')
            steami_screen.face('neutral', compact=True)
        elif humidite < 40 or humidite > 60:
            steami_screen.title('CORRECT')
            steami_screen.face('neutral', compact=True)
        else:
            steami_screen.title('IDEAL')
            steami_screen.face('happy', compact=True)
        mesures = str(round(temperature, 1)) + ' C ' + str(round(humidite)) + ' %'
        steami_screen.subtitle(mesures)
        print(str(mesures))
    else:
        steami_screen.text('Pas de mesure', at='CENTER')
    steami_screen.show()
    utime.sleep_ms(1000)
