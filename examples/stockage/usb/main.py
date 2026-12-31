"""Stockage : température dans le fichier du disque USB.

Renomme le fichier du disque USB en MESURES.CSV, l'efface, puis y ajoute la température (°C)
toutes les 2 secondes, une ligne par mesure, et l'écrit aussi dans la console. Le fichier est
écrit dans la flash externe W25Q64 par le DAPLink et garde son contenu après un redémarrage.
Boucle sans fin : Ctrl-C pour arrêter.

Attention : le programme efface le contenu actuel du fichier du disque USB. Pour voir les lignes
sur le lecteur STEAMI, débrancher le câble USB, et aussi la batterie si elle est branchée, puis
rebrancher (le bouton Reset ne suffit pas).

C'est le programme en blocs de la page Stockage du wiki, écrit comme les blocs le régénèrent.

Matériel : le pont I2C du DAPLink et le capteur de température de la carte, aucun montage. Toutes
les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from steami import UsbFile
from steami import Temperature
import utime

steami_usbfile = UsbFile()
steami_temperature = Temperature()

steami_usbfile.set_name('MESURES', 'CSV')
steami_usbfile.clear()

while True:
    steami_usbfile.write_line(str(steami_temperature.read()))
    print(str(steami_temperature.read()))
    utime.sleep(2)
