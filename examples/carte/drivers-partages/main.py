"""Carte : les drivers partagés.

Affiche chaque seconde la température sur la console série (`mpremote`), sans fin (Ctrl-C pour
arrêter), en faisant à la main ce que fait la classe `Temperature` : BME280 sur une V1c, WSEN-HIDS
sur une V1a ou une V1b. Au démarrage, il dit si la carte n'a pas de capteur de lumière (c'est le
cas d'une V1c).

Matériel : capteur de température et d'humidité de la révision. Aucun montage.
`Steami.claim()` prépare le driver du composant et dit s'il répond (`Status.OK`). Si le capteur
ne répond pas ou si une lecture échoue, la ligne affiche `nan`.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Chip, Function, Status, Steami

Steami.begin()
if not Steami.has(Function.LIGHT):
    print('Pas de capteur de lumière sur cette carte')

while True:
    temperature = float('nan')
    try:
        if Steami.is_v1c():
            if Steami.claim(Chip.BME280) == Status.OK:
                temperature = Steami.bme280().temperature()
        elif Steami.claim(Chip.WSEN_HIDS) == Status.OK:
            temperature = Steami.wsen_hids().temperature()
    except OSError:
        pass  # une lecture a échoué : la ligne affiche nan
    print('Température : {:.2f} °C'.format(temperature))
    sleep(1)
