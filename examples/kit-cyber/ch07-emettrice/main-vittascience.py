"""Kit cybersécurité, chapitre 7 : carte émettrice, version en blocs Vittascience.

D'après le livret Kit cybersécurité de Vittascience, chapitre 7, CC BY-NC-SA.

Carte émettrice : le bouton A envoie par radio le bon mot de passe (`password`), le bouton B envoie
un texte qui n'est pas le mot de passe (`NIMPORTE QUOI`). La carte coffre-fort ne s'ouvre qu'avec
le bon, reçu lettre pour lettre. L'écran affiche le titre « Émettrice » et le nom radio de la
carte, avec les icônes d'activité radio en haut.

Un envoi bloque la carte environ 0,8 s pour un message de 22 octets au plus, puis 0,6 s par tranche
de 22 octets en plus (mesuré sur V1c), et jusqu'à 3 s de plus si d'autres cartes émettent : le
programme teste « a été appuyé » (le bouton appuyé depuis le dernier test), pas « est appuyé ».

Matériel : deux cartes STeaMi (coffre-fort et émettrice).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Radio
from steami import Screen
from steami import Buttons
import utime

steami_screen = Screen()
steami_screen.begin()
steami_radio = Radio()
steami_buttons = Buttons()

steami_radio.set_group(0)
steami_screen.clear()
steami_screen.title('Émettrice')
steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
steami_screen.show()
steami_radio.show_activity(steami_screen)

while True:
    if steami_buttons.was_pressed('A'):
        steami_radio.send('password')
    if steami_buttons.was_pressed('B'):
        steami_radio.send('NIMPORTE QUOI')
    utime.sleep_ms(50)
