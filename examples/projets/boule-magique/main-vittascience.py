"""Petit projet : une boule magique, version en blocs.

Penser à une question, poser la carte écran vers le bas, puis la retourner : une réponse tirée au
hasard s'affiche. Plus simple que `main.py`, qui dessine le triangle et fait apparaître la réponse
peu à peu.

Matériel : l'accéléromètre et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import random
from steami import Accelerometer
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_accelerometer = Accelerometer()

reponses = ['Oui', 'Non', 'Bien sûr', 'Peut-être', 'Jamais', 'Plus tard']
retournee = False
steami_screen.clear()
steami_screen.title('Une question ?')
steami_screen.text('Retourne-moi', at='CENTER')
steami_screen.show()
print('Poser la carte écran vers le bas, puis la retourner')

while True:
    position = steami_accelerometer.orientation()
    if position == 'SCREEN_DOWN':
        retournee = True
    elif position == 'SCREEN_UP' and retournee:
        retournee = False
        reponse = random.choice(reponses)
        print('Réponse : ' + str(reponse))
        steami_screen.clear()
        steami_screen.title('La boule dit')
        steami_screen.text(str(reponse), at='CENTER')
        steami_screen.show()
    utime.sleep_ms(50)
