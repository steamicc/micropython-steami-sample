"""Activité « Calibrer la boussole » : vérifier le cap (programme en blocs Vittascience).

Au démarrage, l'écran affiche « Tourner » pendant l'étalonnage de la boussole (12 secondes) :
tourner lentement la carte dans toutes les directions. Le programme dessine ensuite une rose des
vents qui suit le cap, à comparer avec une boussole. N'enregistre rien sur la carte.

Matériel : la boussole (magnétomètre) et l'écran de la carte, sur toutes les révisions, loin
des aimants et des pièces métalliques.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami import Compass
import utime

steami_screen = Screen()
steami_screen.begin()
steami_compass = Compass()

steami_screen.clear()
steami_screen.title('Tourner')
steami_screen.show()
steami_compass.calibrate()

while True:
    steami_screen.clear()
    steami_screen.compass(steami_compass.heading())
    steami_screen.show()
    utime.sleep_ms(200)
