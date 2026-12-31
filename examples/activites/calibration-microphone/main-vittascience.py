"""Activité « Calibrer le microphone », version en blocs Vittascience.

Le programme de la page Blocs du wiki : la référence (70 dB, à remplacer par le niveau lu sur
un sonomètre) est écrite dans le programme. Un appui sur A mesure l'écart
(moyenne de 25 mesures moins la référence), puis l'écran affiche le niveau corrigé (mesure - écart). Ne modifie rien sur la carte.

Matériel : le microphone et l'écran de la carte, sur toutes les révisions, un sonomètre et un
haut-parleur.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Microphone
from steami import Buttons
import utime
from steami import Screen

steami_screen = Screen()
steami_screen.begin()
steami_microphone = Microphone()
steami_buttons = Buttons()

reference = 70
ecart = 0

while True:
    mesure = steami_microphone.read()
    if steami_buttons.was_pressed('A'):
        somme = 0
        for count in range(25):
            somme = somme + steami_microphone.read()
            utime.sleep_ms(200)
        ecart = somme / 25 - reference
    steami_screen.clear()
    steami_screen.title('Son')
    steami_screen.value(round(mesure - ecart), unit='dB')
    steami_screen.show()
    utime.sleep_ms(200)
