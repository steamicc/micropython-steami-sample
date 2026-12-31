"""Petit projet : un badge animé, version en blocs.

Écrit comme les blocs le régénèrent. Un nom entouré de points qui tournent. A change la couleur, B
ajoute un visage, et la carte posée écran vers le bas efface son dessin. Quatre couleurs, au lieu
de cinq dans `main.py`.

Matériel : l'écran, l'accéléromètre et les boutons A et B de la carte. Aucun montage, toutes les
révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import math
from steami import Accelerometer
from steami import Buttons
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()
steami_accelerometer = Accelerometer()


def dessiner(couleur, visage, image):
    steami_screen.clear()
    if visage:
        steami_screen.title(str(nom), color=couleur)
        steami_screen.face('happy', compact=True, color=couleur)
    else:
        if petit:
            steami_screen.text(str(nom), at='CENTER', color=couleur)
        else:
            steami_screen.value(nom, unit='', color=couleur)
    for i in range(0, 12, 1):
        if (i - image) % 4 == 0:
            steami_screen.circle(
                steami_screen.u(places_x[int(i)]),
                steami_screen.u(places_y[int(i)]),
                steami_screen.u(4),
                color=couleur,
                fill=True,
            )
        else:
            steami_screen.circle(
                steami_screen.u(places_x[int(i)]),
                steami_screen.u(places_y[int(i)]),
                steami_screen.u(4),
                color=(68, 68, 68),
                fill=True,
            )
    steami_screen.show()


nom = 'Camille'
# Sur l'écran de 128 pixels, un nom de plus de six lettres s'écrit en petit
petit = steami_screen.width == 128 and len(nom) > 6
couleurs = [(255, 255, 85), (119, 255, 119), (255, 85, 85), (255, 255, 255)]
places_x = []
places_y = []
for i in range(0, 12, 1):
    radians = i * (math.pi / 6)
    places_x.append(64 + 56 * math.cos(radians))
    places_y.append(64 + 56 * math.sin(radians))
numero = 0
visage = False
image = 0
while True:
    if steami_buttons.was_pressed('A'):
        numero = (numero + 1) % len(couleurs)
    if steami_buttons.was_pressed('B'):
        visage = not visage
    if steami_accelerometer.orientation() == 'SCREEN_DOWN':
        steami_screen.clear()
        steami_screen.show()
    else:
        dessiner(couleurs[int(numero)], visage, image)
        image = image + 1
    utime.sleep_ms(120)
