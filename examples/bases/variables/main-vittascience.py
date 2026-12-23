"""Bases de Python : les variables, version en blocs.

Même programme que `main.py`, écrit comme les blocs le régénèrent : A ajoute 1, B retire 1, MENU
remet à zéro. La variable `compte` garde le nombre d'un tour de boucle à l'autre.

Matériel : les boutons et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Buttons
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()

compte = 0

while True:
    if steami_buttons.was_pressed('A'):
        compte = compte + 1
    if steami_buttons.was_pressed('B'):
        compte = compte - 1
    if steami_buttons.was_pressed('MENU'):
        compte = 0
    steami_screen.clear()
    steami_screen.title('Compteur')
    steami_screen.value(compte, unit='')
    steami_screen.subtitle('A +1   B -1')
    steami_screen.show()
    utime.sleep_ms(50)
