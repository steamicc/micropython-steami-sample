"""Carte : ses propres drivers.

Crée soi-même les drivers du fichier du disque USB, sur le bus interne de la carte
(`Steami.i2c()`), et affiche chaque seconde le nom du fichier sur la console série (`mpremote`),
sans le modifier, sans fin (Ctrl-C pour arrêter). Écrit « DAPLink non détecté » quand le pont ne
répond pas.

Matériel : pont I2C du DAPLink (0x3B) et son fichier du disque USB, sur toutes les révisions.
Aucun montage. Le bus interne est unique : le programme ne crée pas un second `I2C` sur les
mêmes broches.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . run main.py`.
"""

from time import sleep

from daplink_bridge import DaplinkBridge
from daplink_flash import DaplinkFlash
from steami import Steami

pont = DaplinkBridge(Steami.i2c())  # le bus interne de la carte
fichier = DaplinkFlash(pont)

while True:
    try:
        nom, ext = fichier.get_filename()
        print("Fichier du disque USB : {}.{}".format(nom, ext))
    except OSError:
        print("DAPLink non détecté")
    sleep(1)
