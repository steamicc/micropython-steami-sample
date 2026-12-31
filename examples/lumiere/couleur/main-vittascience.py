"""Lumière : lumière et couleur, version en blocs Vittascience.

Écrit dans la console, chaque seconde, la lumière puis la composante rouge, en nombres bruts du
capteur, sans unité, qui augmentent avec la lumière. Boucle sans fin : Ctrl-C pour arrêter.

C'est le programme en blocs de la page Lumière du wiki, écrit comme les blocs le régénèrent ;
`main.py` est la version complète (trois composantes, message si le capteur manque).

Matériel : le capteur APDS-9960 (I2C, `0x39`), présent sur V1a et V1b seulement, aucun montage.
Une V1c n'a pas de capteur de lumière ni de couleur.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Light
from steami import Color
import utime

steami_light = Light()
steami_color = Color()

while True:
    print(str(steami_light.read()))
    print(str(steami_color.red()))
    utime.sleep(1)
