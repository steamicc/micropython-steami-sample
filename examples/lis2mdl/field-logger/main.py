"""LIS2MDL : le journal du champ magnétique.

Mesure le champ magnétique sur x, y et z (µT), son intensité |B| (µT) et la température du capteur
(°C) une fois par seconde pendant 60 secondes, et écrit chaque ligne au format CSV sur la console
série (`mpremote`) et dans le fichier LIS2MDL.CSV du disque USB :
  secondes,x_ut,y_ut,z_ut,norme_ut,temperature_c
  0,12.30,-4.50,38.10,40.25,27.50
À la fin, la console écrit `Enregistrement terminé.` et le programme s'arrête.

ATTENTION, ce programme écrit dans la flash externe du DAPLink : il nomme LIS2MDL.CSV le fichier
du disque USB, qui est unique, et y ajoute ses lignes à la suite de celles qui existent, chaque
exécution commençant par un en-tête et ses secondes repartant de 0. Avec `EFFACER_AU_DEMARRAGE` à
`True`, toute la flash du DAPLink est effacée au démarrage (DESTRUCTIF) : sauvegarder avant ce qu'il
faut garder. Pour voir les nouvelles lignes sur le lecteur STEAMI, débrancher le câble USB, et aussi
la batterie si elle est branchée, puis rebrancher, puis ouvrir le fichier dans un tableur.

Matériel : le magnétomètre LIS2MDL (I2C, `0x1E`) et le pont I2C du DAPLink (`0x3b`), sur le bus
interne (`Steami.i2c()`), aucun montage, sur toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from daplink_bridge import DaplinkBridge
from daplink_flash import DaplinkFlash
from lis2mdl import LIS2MDL
from steami import Steami

# Mettre à True pour effacer la flash du DAPLink au démarrage (DESTRUCTIF).
EFFACER_AU_DEMARRAGE = False

DUREE_S = 60
PERIODE_MS = 1000


i2c = Steami.i2c()
capteur = LIS2MDL(i2c)
pont = DaplinkBridge(i2c)
fichier = DaplinkFlash(pont)

if EFFACER_AU_DEMARRAGE:
    fichier.clear_flash()
    sleep_ms(500)
    print('Flash effacée.')
fichier.set_filename('LIS2MDL', 'CSV')

debut_ms = ticks_ms()

entete = 'secondes,x_ut,y_ut,z_ut,norme_ut,temperature_c'
print(entete)
fichier.write_line(entete)

while True:
    ecoule_s = ticks_diff(ticks_ms(), debut_ms) // 1000
    x_ut, y_ut, z_ut = capteur.magnetic_field_ut()
    norme_ut = (x_ut * x_ut + y_ut * y_ut + z_ut * z_ut) ** 0.5
    temperature_c = capteur.temperature()

    ligne = '{},{:.2f},{:.2f},{:.2f},{:.2f},{:.2f}'.format(
        ecoule_s,
        x_ut,
        y_ut,
        z_ut,
        norme_ut,
        temperature_c,
    )

    print(ligne)
    fichier.write_line(ligne)

    if ecoule_s >= DUREE_S:
        break

    sleep_ms(PERIODE_MS)

print()
print('Enregistrement terminé.')
print('Le fichier CSV est disponible sur le disque USB du DAPLink.')
