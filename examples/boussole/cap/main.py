"""Boussole : rose des vents.

Dessine sur l'écran une rose des vents qui suit le cap de la boussole (0° quand le haut de l'écran
pointe vers le nord, `N` et l'aiguille montrent alors le nord) et écrit la direction (`N`, `NE`,
`E`, `SE`, `S`, `SW`, `W` ou `NW`) dans la console, cinq fois par seconde. Carte tenue à plat : le
cap n'est juste que dans cette position. Boucle sans fin : Ctrl-C pour arrêter.

C'est le programme en blocs de la page Boussole du wiki, écrit comme les blocs le régénèrent.

Matériel : le magnétomètre LIS2MDL (I2C, `0x1E`) et l'écran de la carte, aucun montage. Même
programme sur toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami import Compass
import utime

steami_screen = Screen()
steami_screen.begin()
steami_compass = Compass()

while True:
    steami_screen.clear()
    steami_screen.compass(steami_compass.heading())
    steami_screen.show()
    print(steami_compass.direction())
    utime.sleep_ms(200)
