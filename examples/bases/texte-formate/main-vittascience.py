"""Bases de Python : écrire une valeur dans un texte, version en blocs.

Écrit comme les blocs le régénèrent. Place des mesures arrondies dans une phrase, avec le bloc qui
réunit des textes à la place du `f` de `main.py`.

Matériel : les capteurs de température et d'humidité de la carte. Aucun montage, toutes les
révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Humidity
from steami import Temperature
import utime

steami_temperature = Temperature()
steami_humidity = Humidity()

while True:
    temperature = round(steami_temperature.read(), 1)
    humidite = round(steami_humidity.read())
    print('Il fait ' + str(temperature) + ' °C, avec ' + str(humidite) + " % d'humidité.")
    utime.sleep(2)
