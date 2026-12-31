"""Jauge de batterie : le journal de la batterie, version en blocs.

Écrit comme les blocs le régénèrent. Une ligne par minute dans BATTERIE.CSV, sur le disque USB :
secondes, tension, charge et courant.

Matériel : la batterie et la mémoire du disque USB de la carte. Aucun montage, toutes les
révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Battery
from steami import UsbFile
import utime

steami_battery = Battery()
steami_usbfile = UsbFile()

pret = steami_usbfile.set_name('BATTERIE', 'CSV')
if pret and steami_usbfile.is_empty():
    steami_usbfile.write_line(str('secondes;tension_V;charge_pct;courant_mA'))
debut = utime.ticks_ms()
while pret:
    secondes = int(utime.ticks_diff(utime.ticks_ms(), debut) / 1000)
    ligne = (
        str(secondes)
        + ';'
        + str(steami_battery.voltage())
        + ';'
        + str(steami_battery.percent())
        + ';'
        + str(steami_battery.current())
    )
    steami_usbfile.write_line(str(ligne))
    print(str(ligne))
    utime.sleep(60)
