"""Le chronomètre de réaction, version en blocs.

Écrit comme les blocs le régénèrent. Cinq manches : attendre « GO ! » sur l'écran, puis appuyer sur
A le plus vite possible. Un appui avant « GO ! » perd la manche. Avec le bouton A et l'écran, au
lieu du D-PAD et de la console de `main.py`.

Matériel : le bouton A et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import random
from steami import Buttons
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()


def afficher(titre, texte):
    steami_screen.clear()
    steami_screen.title(str(titre))
    steami_screen.text(str(texte), at='CENTER')
    steami_screen.show()


temps = []
for manche in range(1, 6, 1):
    afficher('Manche ' + str(manche), 'Attendre...')
    utime.sleep_ms(random.randint(1000, 5000))
    if steami_buttons.was_pressed('A'):
        afficher('Trop tôt !', 'Manche perdue')
    else:
        afficher('Bouton A', 'GO !')
        debut = utime.ticks_ms()
        while not steami_buttons.was_pressed('A'):
            utime.sleep_ms(1)
        reaction = utime.ticks_diff(utime.ticks_ms(), debut)
        temps.append(reaction)
        print('Temps de réaction : ' + str(reaction) + ' ms')
        afficher('Temps', str(reaction) + ' ms')
    utime.sleep_ms(1500)
    oublier = steami_buttons.was_pressed('A')
if len(temps) > 0:
    print('Meilleur : ' + str(min(temps)) + ' ms')
    afficher('Meilleur temps', str(min(temps)) + ' ms')
else:
    afficher('Fini', 'Aucun temps')
