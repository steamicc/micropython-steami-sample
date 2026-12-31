"""Petit projet : la patate chaude, version en blocs.

Écrit comme les blocs le régénèrent. A lance la partie, puis passe la patate à une autre carte,
prise au hasard. La passer coûte une seconde. Celle qui la tient à la fin du temps a perdu.
N'importe quelle carte peut relancer, contrairement à `main.py`.

Matériel : deux cartes ou plus, avec la pile radio : écran, buzzer et bouton A. Toutes les
révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import random
from steami import Buttons
from steami import Radio
from steami import Screen
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()
steami_radio = Radio()


def annoncer():
    steami_radio.advertise(nom, str(passe) + ':' + str(porteur) + ':' + str(reste))


def donner(secondes):
    global passe, porteur, reste
    autres = steami_radio.devices('STeaMi-')
    if len(autres) > 0:
        passe = passe + 1
        porteur = random.choice(autres)[-4:]
        reste = secondes
        print('Patate pour ' + str(porteur))
        annoncer()


def ecouter():
    global passe, porteur, reste
    for carte in steami_radio.devices('STeaMi-'):
        morceaux = str(steami_radio.value(carte)).split(':')
        if len(morceaux) == 3:
            if int(morceaux[0]) > passe:
                passe = int(morceaux[0])
                porteur = morceaux[1]
                reste = int(morceaux[2])
                annoncer()


def afficher():
    steami_screen.clear()
    steami_screen.title(str(moi))
    if passe == 0:
        steami_screen.text('A : lancer', at='CENTER')
        steami_screen.subtitle('Autres : ' + str(len(steami_radio.devices('STeaMi-'))))
    elif reste == 0:
        steami_screen.text(str(porteur) + ' a perdu', at='CENTER', color=(255, 85, 85))
    elif porteur == moi:
        steami_screen.circle(
            steami_screen.u(64),
            steami_screen.u(64),
            steami_screen.u(30),
            color=(255, 255, 85),
            fill=True,
        )
        steami_screen.subtitle('A : passer !')
    else:
        steami_screen.text('Ouf...', at='CENTER', color=(119, 255, 119))
        steami_screen.subtitle('Chez ' + str(porteur))
    steami_screen.show()


nom = steami_radio.name()
moi = nom[-4:]
passe = 0
porteur = '-'
reste = 0
steami_radio.listen()
annoncer()
seconde = utime.ticks_ms()
while True:
    ecouter()
    if steami_buttons.was_pressed('A'):
        if passe == 0 or reste == 0:
            donner(random.randint(15, 30))
        elif porteur == moi and reste > 1:
            donner(reste - 1)
    if porteur == moi and reste > 0:
        tone(int(660), int(40))
        if utime.ticks_diff(utime.ticks_ms(), seconde) >= 1000:
            seconde = utime.ticks_ms()
            reste = reste - 1
            if reste == 0:
                passe = passe + 1
                print('Perdu')
                annoncer()
                tone(int(150), int(1000))
        utime.sleep_ms(20 * reste)
    afficher()
    utime.sleep_ms(100)
