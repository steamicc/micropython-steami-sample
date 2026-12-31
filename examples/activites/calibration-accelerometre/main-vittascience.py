"""Activité « Calibrer l'accéléromètre », version en blocs Vittascience.

Le programme de la page Blocs du wiki : la pesanteur sert de référence (-1 g sur l'axe z, carte à
plat, écran vers le haut). Un appui sur A mesure l'écart
(moyenne de 50 lectures moins la référence), puis l'écran affiche la mesure corrigée (mesure - écart) en continu. Ne modifie rien sur la carte.

Matériel : l'accéléromètre et l'écran de la carte, sur toutes les révisions.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Accelerometer
from steami import Buttons
import utime
from steami import Screen

steami_screen = Screen()
steami_screen.begin()
steami_accelerometer = Accelerometer()
steami_buttons = Buttons()

reference = -1
ecart = 0

while True:
    mesure = steami_accelerometer.z()
    if steami_buttons.was_pressed('A'):
        somme = 0
        for count in range(50):
            somme = somme + steami_accelerometer.z()
            utime.sleep_ms(20)
        ecart = somme / 50 - reference
    steami_screen.clear()
    steami_screen.title('Axe z')
    steami_screen.value(round(mesure - ecart, 2), unit='g')
    steami_screen.show()
    utime.sleep_ms(200)
