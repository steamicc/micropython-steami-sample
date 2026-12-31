"""Lumière : gestes.

Écrit en titre sur l'écran le geste que le capteur voit passer au-dessus de la carte : la valeur
de `Gesture.read()`, relue en boucle et redessinée à chaque tour. Boucle sans fin : Ctrl-C pour
arrêter.

C'est le programme en blocs de la page Lumière du wiki, écrit comme les blocs le régénèrent.

Matériel : le capteur APDS-9960 (I2C, `0x39`), présent sur V1a et V1b seulement, et l'écran de la
carte, aucun montage. Une V1c n'a pas de capteur de gestes.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami import Gesture

steami_screen = Screen()
steami_screen.begin()
steami_gesture = Gesture()

while True:
    steami_screen.clear()
    steami_screen.title(steami_gesture.read())
    steami_screen.show()
