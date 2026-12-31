"""Petit projet : le jeu de réflexes, version en blocs.

Écrit comme les blocs le régénèrent. A lance dix manches. À chaque ordre, obéir le plus vite
possible : pencher la carte à gauche ou à droite, appuyer sur une flèche de la croix, ou approcher
la main du capteur de distance. Une manche dure 5 secondes au plus. L'ordre suivant attend que la
carte soit revenue à plat.

Matériel : l'accéléromètre, le capteur de distance, la croix, l'écran, le buzzer et le bouton A de
la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.86.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import random
from steami import Accelerometer
from steami import Buttons
from steami import Distance
from steami import Screen
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()
steami_accelerometer = Accelerometer()
steami_distance = Distance()


def dire(titre, texte, bas):
    steami_screen.clear()
    steami_screen.title(str(titre))
    steami_screen.text(str(texte), at='CENTER')
    steami_screen.subtitle(bas)
    steami_screen.show()


def main_proche():
    mesure = steami_distance.read()
    return mesure > 0 and mesure < 100


def attendre_repos():
    dire('Attention', 'Carte à plat', 'mains à côté')
    attente = random.randint(1500, 4000)
    debut = utime.ticks_ms()
    while utime.ticks_diff(utime.ticks_ms(), debut) < attente:
        pente = steami_accelerometer.y()
        if pente > 0.2 or pente < -0.2:
            debut = utime.ticks_ms()
        elif main_proche():
            debut = utime.ticks_ms()
        utime.sleep_ms(10)


def a_obei(ordre):
    reponse = False
    if ordre == 'PENCHER A GAUCHE':
        reponse = steami_accelerometer.y() < -0.4
    elif ordre == 'PENCHER A DROITE':
        reponse = steami_accelerometer.y() > 0.4
    elif ordre == 'FLECHE DU HAUT':
        reponse = steami_buttons.is_pressed('UP')
    elif ordre == 'FLECHE DU BAS':
        reponse = steami_buttons.is_pressed('DOWN')
    else:
        reponse = main_proche()
    return reponse


ordres = [
    'PENCHER A GAUCHE',
    'PENCHER A DROITE',
    'FLECHE DU HAUT',
    'FLECHE DU BAS',
    'COUVRIR CAPTEUR',
]
dire('Reflexes', 'A : partir', 'dix ordres')
while True:
    while steami_buttons.wait_for_press() != 'A':
        pass
    total = 0
    for manche in range(1, 11, 1):
        ordre = random.choice(ordres)
        attendre_repos()
        dire('Vite !', ordre, str(manche) + ' / 10')
        debut = utime.ticks_ms()
        temps = 0
        while temps < 5000 and not a_obei(ordre):
            utime.sleep_ms(5)
            temps = utime.ticks_diff(utime.ticks_ms(), debut)
        print(ordre + ' : ' + str(temps) + ' ms')
        total = total + temps
        tone(int(880), int(150))
        dire('Temps', str(temps) + ' ms', str(manche) + ' / 10')
        utime.sleep_ms(1200)
    print('Moyenne : ' + str(int(total / 10)) + ' ms')
    dire('Moyenne', str(int(total / 10)) + ' ms', 'A : rejouer')
