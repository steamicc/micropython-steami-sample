"""BME280 : la station météo.

Mesure la température, la pression et l'humidité du BME280 toutes les 5 secondes, en mode normal
(le capteur mesure seul), calcule l'altitude avec la formule barométrique du pilote et ajoute
chaque mesure au fichier WEATHER.CSV du disque USB. La console série (`mpremote`) écrit :
  T : 23.4 C  P : 1013.2 hPa  H : 45.1 %RH  Alt : 12 m
Boucle sans fin (Ctrl-C pour arrêter).

ATTENTION, ce programme écrit dans la flash externe du DAPLink : il ajoute des lignes à la fin du
fichier du disque USB, qui est unique et garde son contenu après un redémarrage. Il ne l'efface
jamais : une nouvelle exécution ajoute ses lignes à la suite. Pour repartir d'un fichier vide,
appeler une fois `fichier.clear_flash()`, puis `fichier.read_sector(0)` pour attendre la fin de
l'effacement. L'en-tête CSV n'est écrit que si le fichier est vide (son premier octet vaut `0xFF` ;
`read_sector()` rend des octets bruts). Pour voir les nouvelles lignes sur le lecteur STEAMI,
débrancher le câble USB, et aussi la batterie si elle est branchée, puis rebrancher.

Matériel : le BME280 (I2C, `0x76`), présent sur V1c seulement, et le pont I2C du DAPLink (`0x3b`),
sur le bus interne (`Steami.i2c()`), aucun montage. Sur une V1a ou une V1b, le programme s'arrête
avec une erreur `OSError` à la création du pilote. Pour une altitude juste, ajuster la pression au
niveau de la mer à la météo du jour (`sensor.sea_level_pressure_hpa`).

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from bme280 import BME280
from bme280.const import FILTER_16, OSRS_X2, OSRS_X16, STANDBY_1000_MS
from daplink_bridge import DaplinkBridge
from daplink_flash import DaplinkFlash
from steami import Steami

i2c = Steami.i2c()

capteur = BME280(i2c)
pont = DaplinkBridge(i2c)
fichier = DaplinkFlash(pont)

# Régler la pression au niveau de la mer sur les conditions locales pour une altitude juste
# capteur.sea_level_pressure_hpa = 1020.0

# Configuration pour la météo : pression à haute résolution, température et humidité moyennes
capteur.set_oversampling(temperature=OSRS_X2, pressure=OSRS_X16, humidity=OSRS_X2)
capteur.set_iir_filter(FILTER_16)
capteur.set_continuous(standby=STANDBY_1000_MS)

# Préparation de l'écriture dans la flash
fichier.set_filename('WEATHER', 'CSV')

# Le fichier n'est jamais effacé ici : une nouvelle exécution ajoute ses lignes à la suite. Pour
# repartir de zéro, appeler une fois fichier.clear_flash(), puis read_sector(0) pour attendre la
# fin. L'en-tête CSV n'est écrit que si le fichier est vide (son premier octet vaut 0xFF ;
# read_sector() rend des octets bruts).
try:
    fichier_vide = fichier.read_sector(0)[0] == 0xFF
except OSError:
    fichier_vide = True
if fichier_vide:
    fichier.write_line('temperature;pression;humidite;altitude')

while True:
    temperature, pression, humidite = capteur.read()
    altitude = capteur.altitude(pressure_hpa=pression)

    print(
        'T : {:.1f} C  P : {:.1f} hPa  H : {:.1f} %RH  Alt : {:.0f} m'.format(
            temperature, pression, humidite, altitude
        )
    )
    fichier.write_line(
        '{:.1f};{:.1f};{:.1f};{:.0f}'.format(temperature, pression, humidite, altitude)
    )

    sleep(5)
