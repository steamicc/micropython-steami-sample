"""Distance : proximité.

Allume la LED rouge de la carte quand un objet passe à moins de 10 cm (100 mm) du capteur, et
l'éteint sinon. Le test est refait dix fois par seconde. Boucle sans fin : Ctrl-C pour arrêter.

C'est le programme en blocs de la page Distance du wiki, écrit comme les blocs le régénèrent.

Matériel : le capteur de temps de vol VL53L1X (I2C) et la LED rouge de la carte, aucun montage.
Même programme sur toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from steami import Proximity
from steami import Led
import utime

steami_proximity = Proximity()
steami_led = Led()

while True:
    if steami_proximity.is_near(100):
        steami_led.on(Led.RED)
    else:
        steami_led.off(Led.RED)
    utime.sleep_ms(100)
