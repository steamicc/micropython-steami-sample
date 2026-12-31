"""WSEN-HIDS : le journal d'humidité et de température.

Mesure l'humidité et la température toutes les 5 secondes et les écrit au format CSV, sur la
console série (`mpremote`) et dans le fichier DATA.CSV du disque USB. Chaque ligne donne les
secondes écoulées depuis le démarrage, l'humidité en %RH et la température en °C :
  secondes,humidite,temperature
  0,45.12,23.48
  5,45.20,23.47
L'en-tête s'écrit à chaque lancement, sur la console et dans le fichier. Boucle sans fin (Ctrl-C
pour arrêter).

ATTENTION, ce programme écrit dans la flash externe du DAPLink : il nomme DATA.CSV le fichier du
disque USB, qui est unique, et y ajoute ses lignes à la suite de celles qui existent, une nouvelle
exécution ajoutant les siennes après un nouvel en-tête. Avec `EFFACER_AU_DEMARRAGE` à `True`, toute
la flash du DAPLink est effacée au démarrage (DESTRUCTIF) : sauvegarder avant ce qu'il faut garder.
Pour voir les nouvelles lignes sur le lecteur STEAMI, débrancher le câble USB, et aussi la batterie
si elle est branchée, puis rebrancher.

Matériel : le WSEN-HIDS (I2C, `0x5F`), présent sur V1a et V1b seulement, et le pont I2C du DAPLink
(`0x3b`), sur le bus interne (`Steami.i2c()`), aucun montage. Sur une V1c, qui a un BME280 à la
place, le programme s'arrête avec une erreur `OSError` à la création du pilote.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from daplink_bridge import DaplinkBridge
from daplink_flash import DaplinkFlash
from steami import Steami
from wsen_hids import WSEN_HIDS

# Mettre à True pour effacer la flash du DAPLink au démarrage (DESTRUCTIF).
EFFACER_AU_DEMARRAGE = False

i2c = Steami.i2c()
capteur = WSEN_HIDS(i2c)
pont = DaplinkBridge(i2c)
fichier = DaplinkFlash(pont)

fichier.set_filename('DATA', 'CSV')
if EFFACER_AU_DEMARRAGE:
    fichier.clear_flash()
    sleep_ms(500)
    print('Flash effacée.')

debut_ms = ticks_ms()

print('secondes,humidite,temperature')
fichier.write_line('secondes,humidite,temperature')

while True:
    humidite, temperature = capteur.read_one_shot()
    ecoule_s = ticks_diff(ticks_ms(), debut_ms) // 1000

    print('{},{:.2f},{:.2f}'.format(ecoule_s, humidite, temperature))
    fichier.write_line('{},{:.2f},{:.2f}'.format(ecoule_s, humidite, temperature))

    sleep_ms(5000)
