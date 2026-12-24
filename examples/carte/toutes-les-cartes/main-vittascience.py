"""Carte : un programme pour toutes les cartes, version en blocs Vittascience.

Même programme que `main.py` : affiche chaque seconde, sur la console série (`mpremote`), la
température, la pression, l'altitude et la distance, puis recommence sans fin (Ctrl-C pour
arrêter). Au démarrage, il écrit le nom du capteur de température (BME280 sur une V1c).

Il diffère de `main.py` : les capteurs gardent les noms `steami_temperature`, `steami_pressure`
et `steami_distance` (au lieu de `temperature`, `pression` et `distance`), et la pause utilise
`utime.sleep`.

Matériel : capteur de température et de pression, capteur de distance VL53L1X. Aucun montage.
Une mesure qui manque s'écrit `nan` (et -1 pour la distance).

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Temperature
from steami import Pressure
from steami import Distance
import utime

steami_temperature = Temperature()
steami_pressure = Pressure()
steami_distance = Distance()

if steami_temperature.begin():
    # BME280 sur une V1c
    print('Capteur de température :', steami_temperature.chip())
steami_pressure.begin()
steami_distance.begin()

while True:
    print(
        'Température : {:.2f} °C  Pression : {:.2f} hPa  Altitude : {:.1f} m  Distance : {} mm'.format(
            steami_temperature.read(),
            steami_pressure.read(),
            steami_pressure.altitude(),
            steami_distance.read(),
        )
    )
    utime.sleep(1)
