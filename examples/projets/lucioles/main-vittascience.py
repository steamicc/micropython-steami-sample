"""Petit projet : des lucioles qui s'accordent, version en blocs.

Écrit comme les blocs le régénèrent. Chaque carte s'allume toutes les trois secondes, et rapproche
son éclat de celui de ses voisines. Elle surveille la somme de leurs éclats, au lieu du compte de
chacune comme `main.py`, et ne trie pas les voisines selon leur distance.

Matériel : deux cartes ou plus, avec la pile radio : écran et LED. Toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import random
from steami import Led
from steami import Radio
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_led = Led()
steami_radio = Radio()


def dessiner(allumee, voisines):
    steami_screen.clear()
    steami_screen.circle(
        steami_screen.u(64),
        steami_screen.u(46),
        steami_screen.u(13),
        color=(68, 68, 68),
        fill=True,
    )
    if allumee:
        steami_screen.circle(
            steami_screen.u(64),
            steami_screen.u(74),
            steami_screen.u(21),
            color=(255, 255, 85),
            fill=True,
        )
    else:
        steami_screen.circle(
            steami_screen.u(64),
            steami_screen.u(74),
            steami_screen.u(21),
            color=(68, 68, 68),
            fill=True,
        )
    steami_screen.subtitle('Voisines : ' + str(voisines))
    steami_screen.show()


nom = steami_radio.name()
steami_radio.listen()
eclats = 0
avant = 0
allumee = False
avance = random.randint(0, 3000)
depart = utime.ticks_ms()
dessiner(False, 0)
while True:
    cartes = steami_radio.devices('STeaMi-')
    somme = 0
    for carte in cartes:
        nombre = steami_radio.value(carte)
        if nombre is not None:
            somme = somme + nombre
    passe = utime.ticks_diff(utime.ticks_ms(), depart) + avance
    if somme != avant:
        avant = somme
        ecart = (1825 - passe) % 3000 - 1500
        avance = avance + 0.3 * ecart
    if passe >= 3000:
        depart = utime.ticks_ms()
        avance = 0
        eclats = (eclats + 1) % 1000
        steami_radio.advertise(nom, eclats)
        print('Éclat ' + str(eclats))
        allumee = True
        steami_led.on(Led.GREEN)
        dessiner(True, len(cartes))
    elif allumee and passe >= 400:
        allumee = False
        steami_led.off(Led.GREEN)
        dessiner(False, len(cartes))
    utime.sleep_ms(20)
