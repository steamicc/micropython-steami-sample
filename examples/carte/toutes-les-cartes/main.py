"""Carte : un programme pour toutes les cartes.

Affiche chaque seconde, sur la console série (`mpremote`), la température, la pression,
l'altitude et la distance, puis recommence sans fin (Ctrl-C pour arrêter). Au démarrage, il
écrit le nom du capteur de température (BME280 sur une V1c).

Matériel : capteur de température et de pression, capteur de distance VL53L1X. Aucun montage.
Les classes `Temperature`, `Pressure` et `Distance` du paquet `steami` choisissent le composant
de la révision : le même programme tourne sur une V1a, une V1b et une V1c. Il n'appelle pas
`Steami.begin()` : la première classe démarrée reconnaît la carte. Une mesure qui manque s'écrit
`nan` (et -1 pour la distance).

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Distance, Pressure, Temperature

temperature = Temperature()
pression = Pressure()
distance = Distance()

if temperature.begin():
    print('Capteur de température :', temperature.chip())  # BME280 sur une V1c
pression.begin()
distance.begin()

while True:
    print(
        'Température : {:.2f} °C  Pression : {:.2f} hPa  Altitude : {:.1f} m  Distance : {} mm'.format(
            temperature.read(), pression.read(), pression.altitude(), distance.read()
        )
    )
    sleep(1)
