"""Le journal de l'humidité et de la température, version en blocs.

Écrit comme les blocs le régénèrent. Une ligne toutes les cinq secondes dans MESURES.CSV, sur le
disque USB. Marche aussi sur une V1c, contrairement à `main.py`, qui lit le WSEN-HIDS directement.

Matériel : les capteurs d'environnement et la mémoire du disque USB de la carte. Aucun montage,
toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Humidity
from steami import Temperature
from steami import UsbFile
import utime

steami_temperature = Temperature()
steami_humidity = Humidity()
steami_usbfile = UsbFile()

pret = steami_usbfile.set_name('MESURES', 'CSV')
if pret and steami_usbfile.is_empty():
    steami_usbfile.write_line(str('secondes;humidite_pct;temperature_C'))
debut = utime.ticks_ms()
while pret:
    secondes = int(utime.ticks_diff(utime.ticks_ms(), debut) / 1000)
    ligne = (
        str(secondes)
        + ';'
        + str(round(steami_humidity.read(), 1))
        + ';'
        + str(round(steami_temperature.read(), 1))
    )
    steami_usbfile.write_line(str(ligne))
    print(str(ligne))
    utime.sleep(5)
