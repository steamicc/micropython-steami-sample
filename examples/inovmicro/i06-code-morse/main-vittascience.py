"""Fiche I-Novmicro : envoyer des messages en code Morse, version en blocs Vittascience.

D'après la fiche Envoyer des messages en code Morse du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : A joue un point (La, 440 Hz,
100 ms), B un trait (300 ms), et la console série écrit « . » ou « - » à chaque signal.
Les blocs testent « a été appuyé » (`was_pressed`) : un appui pendant un signal est retenu et joué
après. Le son est coupé à l'arrêt (Ctrl-C).

Matériel : le buzzer et les boutons A et B de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Buttons
from steami import no_tone
from steami import tone
import utime

steami_buttons = Buttons()

print('Émetteur Morse prêt. A = point, B = tiret. Ctrl+C pour arrêter.')
try:
    while True:
        if steami_buttons.was_pressed('A'):
            print('.', end='')
            tone(int(440), int(100))
            utime.sleep_ms(100)
        if steami_buttons.was_pressed('B'):
            print('-', end='')
            tone(int(440), int(300))
            utime.sleep_ms(300)
        utime.sleep_ms(20)
finally:
    no_tone()
