"""Magnétomètre : le journal du champ magnétique, version en blocs.

Écrit comme les blocs le régénèrent. Une ligne par seconde dans CHAMP.CSV, sur le disque USB : le
champ sur les trois axes et son intensité. Sans l'arrêt au bout d'une minute de `main.py`.

Matériel : le magnétomètre et la mémoire du disque USB de la carte. Aucun montage, toutes les
révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Magnetometer
from steami import UsbFile
import utime

steami_magnetometer = Magnetometer()
steami_usbfile = UsbFile()

pret = steami_usbfile.set_name('CHAMP', 'CSV')
if pret and steami_usbfile.is_empty():
    steami_usbfile.write_line(str('secondes;x_uT;y_uT;z_uT;intensite_uT'))
debut = utime.ticks_ms()
while pret:
    secondes = int(utime.ticks_diff(utime.ticks_ms(), debut) / 1000)
    ligne = (
        str(secondes)
        + ';'
        + str(round(steami_magnetometer.x(), 1))
        + ';'
        + str(round(steami_magnetometer.y(), 1))
        + ';'
        + str(round(steami_magnetometer.z(), 1))
        + ';'
        + str(round(steami_magnetometer.strength(), 1))
    )
    steami_usbfile.write_line(str(ligne))
    print(str(ligne))
    utime.sleep(1)
