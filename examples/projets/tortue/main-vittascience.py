"""Petit projet : une tortue qui dessine, version en blocs.

Écrit comme les blocs le régénèrent. Une tortue avance et tourne en laissant un trait. A passe au
dessin suivant : carré, étoile, spirale, rosace. Avec trois variables et des fonctions, au lieu de
la classe de `main.py`.

Matériel : l'écran et les boutons de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import math
from steami import Buttons
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()


def aller(nouveau_x, nouveau_y):
    global x, y, angle
    x = nouveau_x
    y = nouveau_y
    angle = 0


def avancer(longueur, couleur):
    global x, y
    radians = angle * (math.pi / 180)
    fin_x = x + longueur * math.cos(radians)
    fin_y = y + longueur * math.sin(radians)
    steami_screen.line(
        steami_screen.u(x),
        steami_screen.u(y),
        steami_screen.u(fin_x),
        steami_screen.u(fin_y),
        color=couleur,
    )
    steami_screen.show()
    utime.sleep_ms(50)
    x = fin_x
    y = fin_y


def tourner(degres):
    global angle
    angle = angle + degres


def carre():
    aller(38, 36)
    for i in range(0, 4, 1):
        avancer(52, (255, 255, 255))
        tourner(90)


def etoile():
    aller(28, 51)
    for i in range(0, 5, 1):
        avancer(72, (255, 255, 85))
        tourner(144)


def spirale():
    aller(64, 64)
    for i in range(0, 48, 1):
        avancer(1.28 * i, (119, 255, 119))
        tourner(91)


def rosace():
    aller(64, 64)
    for i in range(0, 12, 1):
        for j in range(0, 4, 1):
            avancer(28, (255, 85, 85))
            tourner(90)
        tourner(30)


x = 64
y = 64
angle = 0
numero = 0
while True:
    steami_screen.clear()
    steami_screen.show()
    if numero == 0:
        carre()
    elif numero == 1:
        etoile()
    elif numero == 2:
        spirale()
    else:
        rosace()
    while steami_buttons.wait_for_press() != 'A':
        pass
    numero = (numero + 1) % 4
