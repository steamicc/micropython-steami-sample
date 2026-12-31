"""WSEN-PADS : la station de pression.

Lit la pression et la température du WSEN-PADS toutes les 5 secondes, en continu à 10 Hz, les écrit
sur la console série (`mpremote`) et les ajoute au fichier WSTATION.CSV du disque USB :
  P : 1013.25 hPa  T : 22.4 °C
Boucle sans fin (Ctrl-C pour arrêter).

ATTENTION, ce programme écrit dans la flash externe du DAPLink : il ajoute des lignes à la fin du
fichier du disque USB, qui est unique et garde son contenu après un redémarrage. Il ne l'efface
jamais : une nouvelle exécution ajoute ses lignes à la suite. Pour repartir d'un fichier vide,
appeler une fois `fichier.clear_flash()`, puis `fichier.read_sector(0)` pour attendre la fin de
l'effacement. L'en-tête CSV (`temperature;pression`, puis une ligne par mesure) n'est écrit que si
le fichier est vide (son premier octet vaut `0xFF` ; `read_sector()` rend des octets bruts). Pour
voir les nouvelles lignes sur le lecteur STEAMI, débrancher le câble USB, et aussi la batterie si
elle est branchée, puis rebrancher.

Matériel : le WSEN-PADS (I2C, `0x5D`), présent sur V1a et V1b seulement, et le pont I2C du DAPLink
(`0x3b`), sur le bus interne (`Steami.i2c()`), aucun montage. Sur une V1c, qui a un BME280 à la
place, le programme s'arrête avec une erreur `OSError` à la création du pilote.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from daplink_bridge import DaplinkBridge
from daplink_flash import DaplinkFlash
from steami import Steami
from wsen_pads import WSEN_PADS
from wsen_pads.const import ODR_10_HZ

i2c = Steami.i2c()

capteur = WSEN_PADS(i2c)
pont = DaplinkBridge(i2c)
fichier = DaplinkFlash(pont)

capteur.set_continuous(odr=ODR_10_HZ)

# Nom du fichier
fichier.set_filename('WSTATION', 'CSV')

# Le fichier n'est jamais effacé ici : une nouvelle exécution ajoute ses lignes à la suite. Pour
# repartir de zéro, appeler une fois fichier.clear_flash(), puis read_sector(0) pour attendre la
# fin. L'en-tête CSV n'est écrit que si le fichier est vide (son premier octet vaut 0xFF ;
# read_sector() rend des octets bruts).
try:
    fichier_vide = fichier.read_sector(0)[0] == 0xFF
except OSError:
    fichier_vide = True
if fichier_vide:
    fichier.write_line('temperature;pression')

while True:
    pression = capteur.pressure_hpa()
    temperature = capteur.temperature()

    print('P :', pression, 'hPa  T :', temperature, '°C')
    fichier.write_line('{:.1f};{:.1f}'.format(temperature, pression))

    sleep(5)
