"""Carte : le premier programme, version en blocs.

Écrit comme les blocs le régénèrent. Affiche chaque seconde la température sur l'écran (titre
« Bonjour », valeur en °C) et l'écrit dans la console, sans fin.

Matériel : le capteur de température et l'écran de la carte, sur toutes les révisions. Aucun
montage.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Screen
from steami import Temperature
import utime

steami_screen = Screen()
steami_screen.begin()
steami_temperature = Temperature()

while True:
    steami_screen.clear()
    steami_screen.title('Bonjour')
    steami_screen.value(round(steami_temperature.read(), 1), unit='°C')
    steami_screen.show()
    print(str(steami_temperature.read()))
    utime.sleep(1)
