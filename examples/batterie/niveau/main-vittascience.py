"""Batterie : niveau, version en blocs Vittascience.

Le programme de la page Blocs du wiki. Il diffère de `main.py` : l'écran affiche le titre
« Batterie » et une jauge de la charge (de 0 à 100 %), et la console écrit, toutes les 2 secondes,
la tension (V) puis `True` ou `False` selon que la batterie est en charge. Pas de courant
moyen, pas de test de présence de la jauge.

Matériel : l'écran et la jauge BQ27441 de la carte, avec une batterie branchée. Même programme
sur toutes les révisions.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Screen
from steami import Battery
import utime

steami_screen = Screen()
steami_screen.begin()
steami_battery = Battery()

while True:
    steami_screen.clear()
    steami_screen.title('Batterie')
    steami_screen.gauge(steami_battery.percent(), 0, 100)
    steami_screen.show()
    print(str(steami_battery.voltage()))
    print(str(steami_battery.is_charging()))
    utime.sleep(2)
