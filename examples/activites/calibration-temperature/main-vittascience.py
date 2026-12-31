"""Activité « Calibrer la température », version en blocs Vittascience.

Le programme de la page Blocs du wiki : la référence (23,1 °C, à remplacer par la valeur d'un
thermomètre posé à côté de la carte) est écrite dans le programme. Un appui sur A mesure l'écart
(moyenne de 10 mesures moins la référence), puis l'écran affiche la température corrigée (mesure - écart).
Ne modifie rien sur la carte.

Matériel : le capteur de température et l'écran de la carte, sur toutes les révisions, et un
thermomètre.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Temperature
from steami import Buttons
import utime
from steami import Screen

steami_screen = Screen()
steami_screen.begin()
steami_temperature = Temperature()
steami_buttons = Buttons()

reference = 23.1
ecart = 0

while True:
    mesure = steami_temperature.read()
    if steami_buttons.was_pressed('A'):
        somme = 0
        for count in range(10):
            somme = somme + steami_temperature.read()
            utime.sleep_ms(500)
        ecart = somme / 10 - reference
    steami_screen.clear()
    steami_screen.title('Température')
    steami_screen.value(round(mesure - ecart, 1), unit='C')
    steami_screen.show()
    utime.sleep(1)
