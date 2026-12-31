"""Environnement : point de rosée.

Écrit dans la console, toutes les 2 secondes, le point de rosée en °C : la température à laquelle
l'humidité de l'air se condenserait. À 25 °C et 24 % d'humidité, il vaut environ 3 °C. Boucle
sans fin : Ctrl-C pour arrêter.

C'est le programme en blocs de la page Température, humidité, pression du wiki, écrit comme les
blocs le régénèrent.

Matériel : le capteur d'humidité de la carte, aucun montage. V1c : le BME280 (`0x76`). V1a et V1b :
le WSEN-HIDS (`0x5F`).

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from steami import Humidity
import utime

steami_humidity = Humidity()

while True:
    print(str(steami_humidity.dew_point()))
    utime.sleep(2)
