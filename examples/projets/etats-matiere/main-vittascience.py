"""Petit projet : solide, liquide, gaz, version en blocs.

Écrit comme les blocs le régénèrent. Quinze particules, au lieu de vingt dans `main.py`, réagissent
à la température : cette matière imaginaire fond à 26 °C et bout à 30 °C.
Si le capteur ne répond pas, la température n'est pas un nombre : elle est alors différente
d'elle-même, et l'écran affiche « Pas de mesure ».

Matériel : le capteur de température et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import math
import random
from steami import Screen
from steami import Temperature
import utime

steami_screen = Screen()
steami_screen.begin()
steami_temperature = Temperature()


def deplacer(i, etat):
    if etat == 'Solide':
        les_x[int(i)] = 40 + (12 * (i % 5) + random.randint(-1, 1))
        les_y[int(i)] = 94 - (12 * math.floor(i / 5) + random.randint(-1, 1))
    elif etat == 'Liquide':
        les_x[int(i)] = max([34, min([94, les_x[int(i)] + random.randint(-4, 4)])])
        les_y[int(i)] = max([70, min([94, les_y[int(i)] + random.randint(-4, 4)])])
    else:
        les_x[int(i)] = max([37, min([91, les_x[int(i)] + les_vx[int(i)]])])
        les_y[int(i)] = max([37, min([91, les_y[int(i)] + les_vy[int(i)]])])
        if les_x[int(i)] < 38 or les_x[int(i)] > 90:
            les_vx[int(i)] = 0 - les_vx[int(i)]
        if les_y[int(i)] < 38 or les_y[int(i)] > 90:
            les_vy[int(i)] = 0 - les_vy[int(i)]


les_x = []
les_y = []
les_vx = []
les_vy = []
for count in range(15):
    les_x.append(64)
    les_y.append(80)
    les_vx.append(random.randint(-4, 4))
    les_vy.append(random.choice([-3, -2, 2, 3]))
while True:
    temperature = steami_temperature.read()
    if temperature != temperature:
        steami_screen.clear()
        steami_screen.text('Pas de mesure', at='CENTER')
        steami_screen.show()
    else:
        if temperature < 26:
            etat = 'Solide'
            couleur = (85, 85, 255)
        elif temperature < 30:
            etat = 'Liquide'
            couleur = (255, 255, 255)
        else:
            etat = 'Gaz'
            couleur = (255, 85, 85)
        for i in range(0, 15, 1):
            deplacer(i, etat)
        steami_screen.clear()
        steami_screen.rect(
            steami_screen.u(29),
            steami_screen.u(29),
            steami_screen.u(70),
            steami_screen.u(70),
            color=(153, 153, 153),
            fill=False,
        )
        for i in range(0, 15, 1):
            steami_screen.circle(
                steami_screen.u(les_x[int(i)]),
                steami_screen.u(les_y[int(i)]),
                steami_screen.u(4),
                color=couleur,
                fill=True,
            )
        steami_screen.title(str(etat))
        steami_screen.subtitle(str(round(temperature, 1)) + ' C')
        steami_screen.show()
    utime.sleep_ms(30)
