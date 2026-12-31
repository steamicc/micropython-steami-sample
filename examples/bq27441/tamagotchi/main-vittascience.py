"""Jauge de batterie : l'animal virtuel, version en blocs.

Écrit comme les blocs le régénèrent. L'animal a faim ou s'ennuie : choisir la réponse avec haut ou
bas et valider avec A, en moins de cinq secondes. Il s'endort quand la batterie passe sous 10 %.
Avec les visages de la carte, au lieu des dessins de `main.py`.

Matériel : la batterie, l'écran, le buzzer et les boutons de la carte. Aucun montage, toutes les
révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import random
from steami import Battery
from steami import Buttons
from steami import Screen
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()
steami_battery = Battery()


def dessiner(besoin, humeur, choix):
    steami_screen.clear()
    steami_screen.title(str(besoin))
    steami_screen.face(humeur, compact=True)
    if choix == 0:
        steami_screen.subtitle('> manger', 'jouer')
    else:
        steami_screen.subtitle('manger', '> jouer')
    steami_screen.show()


def demander(besoin):
    choix = 0
    debut = utime.ticks_ms()
    while utime.ticks_diff(utime.ticks_ms(), debut) < 5000:
        if steami_buttons.was_pressed('UP') or steami_buttons.was_pressed('DOWN'):
            choix = 1 - choix
        if steami_buttons.was_pressed('A'):
            return choix
        dessiner(besoin, 'sad', choix)
        utime.sleep_ms(50)
    return -1


def montrer(texte, humeur):
    steami_screen.clear()
    steami_screen.title(str(texte))
    steami_screen.face(humeur, compact=True)
    steami_screen.subtitle('Énergie : ' + str(steami_battery.percent()) + ' %')
    steami_screen.show()


besoins = ["J'ai faim", "Je m'ennuie"]
points = 0
while steami_battery.percent() >= 10:
    montrer('Tout va bien', 'sleeping')
    utime.sleep(1)
    besoin = random.randint(0, 1)
    tone(int(400), int(300))
    if demander(besoins[int(besoin)]) == besoin:
        points = points + 1
        tone(int(1000), int(300))
        montrer('Merci !', 'happy')
    else:
        tone(int(200), int(500))
        montrer('Raté', 'angry')
    print('Points : ' + str(points))
    utime.sleep(2)
montrer('Bonne nuit', 'sleeping')
