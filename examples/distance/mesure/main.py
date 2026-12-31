"""Distance : mesure.

Affiche sur l'écran la distance de l'objet qui fait face au capteur, en millimètres, et l'écrit
dans la console, cinq fois par seconde. Quand aucun objet n'est à portée (environ 4 m), la mesure
n'est pas valable et vaut -1. Boucle sans fin : Ctrl-C pour arrêter.

C'est le programme en blocs de la page Distance du wiki, écrit comme les blocs le régénèrent.

Matériel : le capteur de temps de vol VL53L1X (I2C) et l'écran de la carte, aucun montage. Même
programme sur toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami import Distance
import utime

steami_screen = Screen()
steami_screen.begin()
steami_distance = Distance()

while True:
    steami_screen.clear()
    steami_screen.title('Distance')
    steami_screen.value(steami_distance.read(), unit='mm')
    steami_screen.show()
    print(str(steami_distance.read()))
    utime.sleep_ms(200)
