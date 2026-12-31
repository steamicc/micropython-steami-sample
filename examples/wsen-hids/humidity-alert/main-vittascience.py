"""L'alarme d'humidité, version en blocs.

Écrit comme les blocs le régénèrent. Deux bips quand l'humidité de l'air dépasse 70 %, le seuil de
risque de moisissure. Marche aussi sur une V1c, contrairement à `main.py`, qui lit le WSEN-HIDS
directement.

Matériel : le capteur d'humidité et le buzzer de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Humidity
from steami import tone
import utime

steami_humidity = Humidity()

seuil = 70
while True:
    humidite = round(steami_humidity.read(), 1)
    print('Humidité : ' + str(humidite) + ' %')
    if humidite > seuil:
        print('Attention : humidité trop haute')
        for count in range(2):
            tone(int(1500), int(200))
            utime.sleep_ms(300)
    utime.sleep(1)
