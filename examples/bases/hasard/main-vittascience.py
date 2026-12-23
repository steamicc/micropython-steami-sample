"""Bases de Python : le hasard, version en blocs.

Même programme que `main.py`, écrit comme les blocs le régénèrent : un appui sur A tire une activité
au sort dans la liste.

Matériel : le bouton A et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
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

activites = ['Dessiner', 'Lire', 'Danser', 'Ranger', 'Coder', 'Dormir']
steami_screen.clear()
steami_screen.title('Que faire ?')
steami_screen.subtitle('Bouton A')
steami_screen.show()

while True:
    if steami_buttons.was_pressed('A'):
        activite = random.choice(activites)
        print(str(activite))
        steami_screen.clear()
        steami_screen.title('Que faire ?')
        steami_screen.text(str(activite), at='CENTER')
        steami_screen.subtitle('Bouton A')
        steami_screen.show()
    utime.sleep_ms(50)
