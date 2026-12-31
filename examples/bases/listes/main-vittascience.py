"""Bases de Python : les listes, version en blocs.

Même programme que `main.py`, écrit comme les blocs le régénèrent : droite et gauche parcourent la
liste des planètes. L'élément choisi passe par la variable `planete`.

Matériel : la croix et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Buttons
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()

planetes = ['Mercure', 'Vénus', 'Terre', 'Mars', 'Jupiter', 'Saturne', 'Uranus', 'Neptune']
rang = 0

while True:
    if steami_buttons.was_pressed('RIGHT'):
        rang = (rang + 1) % len(planetes)
    if steami_buttons.was_pressed('LEFT'):
        rang = (rang - 1) % len(planetes)
    planete = planetes[int(rang)]
    steami_screen.clear()
    steami_screen.title('Planètes')
    steami_screen.text(str(planete), at='CENTER')
    steami_screen.subtitle(*str(str(rang + 1) + ' sur ' + str(len(planetes))).split('\n'))
    steami_screen.show()
    utime.sleep_ms(50)
