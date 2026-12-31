"""Télémètre : la jauge de distance sur l'écran, version en blocs.

Écrit comme les blocs le régénèrent. La jauge se remplit quand l'objet s'approche : verte, jaune
sous 600 mm, rouge sous 300 mm. Au-delà de 1 m, l'écran affiche « Hors de portée ».

Matériel : le télémètre et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Distance
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_distance = Distance()


def dessiner(distance):
    steami_screen.clear()
    if distance < 0 or distance > 1000:
        steami_screen.title('RADAR')
        steami_screen.value('----', unit='mm')
        steami_screen.subtitle('Hors de portée')
    else:
        if distance < 300:
            steami_screen.gauge(1000 - distance, 0, 1000, color=(255, 85, 85))
        elif distance < 600:
            steami_screen.gauge(1000 - distance, 0, 1000, color=(255, 255, 85))
        else:
            steami_screen.gauge(1000 - distance, 0, 1000, color=(119, 255, 119))
        steami_screen.title('RADAR')
        steami_screen.value(distance, unit='mm')
    steami_screen.show()


while True:
    dessiner(steami_distance.read())
    utime.sleep_ms(50)
