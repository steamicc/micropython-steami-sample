"""Communication : BME280 externe.

Lit chaque seconde un module BME280 branché sur le bus externe (I2C3), à l'adresse 0x77, et affiche
la température (°C), la pression (hPa) et l'humidité (%) sur la console série (`mpremote`). Sans
fin (Ctrl-C pour arrêter).

Matériel : un module BME280 STEMMA QT ou Qwiic (Adafruit, SparkFun...) sur l'un des connecteurs J3
ou J4, ou sur P19 (SCL) et P20 (SDA). Brancher le module avant de lancer le programme. Adresse 0x77
par défaut ; 0x76 si le module le permet (à changer dans le programme). Ce programme utilise le
driver `bme280` du firmware, qui prend le bus en premier paramètre.

Selon la révision : sur une V1a ou une V1b, un câble adaptateur JST PH vers JST SH est nécessaire
pour un module STEMMA QT ou Qwiic ; sur une V1c, le câble se branche directement. Le BME280 de la
V1c est sur le bus interne, à l'adresse 0x76 : il n'est pas concerné.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from bme280 import BME280
from machine import I2C

sensor = BME280(I2C('I2CEXT'), address=0x77)  # 0x76 si le module le permet

while True:
    temperature, pressure, humidity = sensor.read_one_shot()
    print('{:.1f} °C  {:.1f} hPa  {:.0f} %'.format(temperature, pressure, humidity))
    sleep(1)
