"""Microphone : le journal sonore, version en blocs.

Écrit comme les blocs le régénèrent. Environ toutes les dix secondes, une ligne dans SONS.CSV, sur
le disque USB : le niveau moyen et le niveau maximal, estimés sans étalonnage.

Matériel : le microphone et la mémoire du disque USB de la carte. Aucun montage, toutes les
révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Microphone
from steami import UsbFile
import utime

steami_microphone = Microphone()
steami_usbfile = UsbFile()

pret = steami_usbfile.set_name('SONS', 'CSV')
if pret and steami_usbfile.is_empty():
    steami_usbfile.write_line(str('secondes;moyenne_dB;maximum_dB'))
debut = utime.ticks_ms()
while pret:
    secondes = int(utime.ticks_diff(utime.ticks_ms(), debut) / 1000)
    somme = 0
    maximum = 0
    for count in range(100):
        niveau = steami_microphone.read()
        somme = somme + niveau
        maximum = max([maximum, niveau])
        utime.sleep_ms(100)
    ligne = str(secondes) + ';' + str(round(somme / 100, 1)) + ';' + str(round(maximum, 1))
    steami_usbfile.write_line(str(ligne))
    print(str(ligne))
