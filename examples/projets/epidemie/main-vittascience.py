"""Petit projet : simuler une épidémie par radio, version en blocs.

Écrit comme les blocs le régénèrent. Chaque carte est une personne : verte saine, rouge malade,
bleue guérie. A rend malade, B vaccine, MENU rend saine. L'écran compte les cartes malades
entendues, au lieu de montrer un point par carte comme `main.py`.

Matériel : deux cartes ou plus, avec la pile radio : écran et boutons. Toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import random
from steami import Buttons
from steami import Radio
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()
steami_radio = Radio()


def devenir(nouvel_etat):
    global etat, secondes
    etat = nouvel_etat
    secondes = 0
    steami_radio.advertise(nom, etat)
    print('Je suis ' + str(noms[int(etat)]))


def afficher(malades, voisines):
    steami_screen.clear()
    if etat == 0:
        steami_screen.circle(
            steami_screen.u(64),
            steami_screen.u(58),
            steami_screen.u(34),
            color=(119, 255, 119),
            fill=True,
        )
    elif etat == 1:
        steami_screen.circle(
            steami_screen.u(64),
            steami_screen.u(58),
            steami_screen.u(34),
            color=(255, 85, 85),
            fill=True,
        )
    else:
        steami_screen.circle(
            steami_screen.u(64),
            steami_screen.u(58),
            steami_screen.u(34),
            color=(85, 85, 255),
            fill=True,
        )
    steami_screen.text(str(noms[int(etat)]), at='CENTER')
    steami_screen.subtitle('Malades : ' + str(malades) + ' sur ' + str(voisines))
    steami_screen.show()


noms = ['Saine', 'Malade', 'Guérie']
nom = steami_radio.name()
steami_radio.listen()
etat = 0
secondes = 0
devenir(0)
afficher(0, 0)
derniere = utime.ticks_ms()
while True:
    if steami_buttons.was_pressed('A'):
        devenir(1)
    if steami_buttons.was_pressed('B'):
        devenir(2)
    if steami_buttons.was_pressed('MENU'):
        devenir(0)
    if utime.ticks_diff(utime.ticks_ms(), derniere) >= 1000:
        derniere = utime.ticks_ms()
        secondes = secondes + 1
        malades = 0
        cartes = steami_radio.devices('STeaMi-')
        for carte in cartes:
            if steami_radio.value(carte) == 1:
                malades = malades + 1
                signal = steami_radio.rssi(carte)
                proche = signal is not None and signal >= -80
                if etat == 0 and proche:
                    if random.randint(1, 10) == 1:
                        devenir(1)
        if etat == 1 and secondes >= 20:
            devenir(2)
        print('@Graph:Malades:' + str(malades) + '|')
        utime.sleep_ms(50)
        afficher(malades, len(cartes))
    utime.sleep_ms(50)
