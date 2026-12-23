"""Petit projet : une alarme de porte, version en blocs.

Écrit comme les blocs le régénèrent. A sur la carte fixée au cadre de la porte, avec un aimant en
face : elle mesure le champ sur trois axes, porte ouverte, puis porte fermée. Elle ne doit plus
bouger ensuite. B sur la carte à garder avec soi : elle sonne quand la porte s'ouvre, et A la fait
taire.

Matériel : deux cartes avec la pile radio, magnétomètre, écran et buzzer, et un aimant. Toutes les
révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import math
from steami import Buttons
from steami import Magnetometer
from steami import Radio
from steami import Screen
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()
steami_magnetometer = Magnetometer()
steami_radio = Radio()


def afficher(titre, texte, couleur):
    steami_screen.clear()
    steami_screen.title(str(titre))
    steami_screen.value(texte, unit='', color=couleur)
    steami_screen.show()


def attendre(consigne):
    afficher('Puis A', consigne, (153, 153, 153))
    while steami_buttons.wait_for_press() != 'A':
        pass


def mesurer():
    x = 0
    y = 0
    z = 0
    for count in range(10):
        x = x + steami_magnetometer.x() / 10
        y = y + steami_magnetometer.y() / 10
        z = z + steami_magnetometer.z() / 10
        utime.sleep_ms(50)
    return [x, y, z]


def ecart(champ):
    dx = math.fabs(steami_magnetometer.x() - champ[0])
    dy = math.fabs(steami_magnetometer.y() - champ[1])
    dz = math.fabs(steami_magnetometer.z() - champ[2])
    return dx + (dy + dz)


def surveiller():
    effet = 0
    while effet < 100:
        attendre('Ouvrir')
        ouvert = mesurer()
        attendre('Fermer')
        effet = ecart(ouvert)
        if effet < 100:
            afficher('Aimant', 'Trop loin', (255, 85, 85))
            utime.sleep(2)
    limite = max([effet / 8, 30])
    while True:
        change = ecart(ouvert)
        if change > 2 * limite:
            steami_radio.advertise('Porte', 0)
            afficher('Capteur', 'Fermée', (119, 255, 119))
        elif change < limite:
            steami_radio.advertise('Porte', 1)
            afficher('Capteur', 'Ouverte', (255, 85, 85))
        utime.sleep_ms(200)


def recevoir():
    steami_radio.listen()
    silence = False
    while True:
        etat = steami_radio.value('Porte')
        if etat == 1:
            afficher('Alarme', 'Ouverte', (255, 85, 85))
            if steami_buttons.was_pressed('A'):
                silence = True
            if not silence:
                tone(int(1200), int(120))
        elif etat == 0:
            afficher('Alarme', 'Fermée', (119, 255, 119))
            silence = False
        else:
            afficher('Alarme', 'Muet', (153, 153, 153))
        utime.sleep_ms(200)


steami_screen.clear()
steami_screen.title('Alarme')
steami_screen.text('A : sur la porte', at='CENTER')
steami_screen.subtitle('B : avec moi')
steami_screen.show()
if steami_buttons.wait_for_press() == 'B':
    recevoir()
else:
    surveiller()
