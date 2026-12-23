"""Bases de Python : la boucle while, version en blocs.

Même programme que `main.py`, écrit comme les blocs le régénèrent : attend qu'une main s'approche à
moins de 20 cm, puis salue.

Matériel : le capteur de distance et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Distance
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_distance = Distance()

steami_screen.clear()
steami_screen.text('Approche...', at='CENTER')
steami_screen.show()
distance = steami_distance.read()
while distance < 0 or distance > 200:
    utime.sleep_ms(100)
    distance = steami_distance.read()
print('Une main à ' + str(distance) + ' mm')
steami_screen.clear()
steami_screen.face('happy', compact=False)
steami_screen.show()
