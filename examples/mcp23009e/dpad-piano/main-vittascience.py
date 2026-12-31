"""D-PAD : le piano, version en blocs.

Écrit comme les blocs le régénèrent. Chaque flèche joue une note tant qu'elle est tenue : do, ré,
mi, fa. Avec A tenu en même temps, la note est une octave plus haut.

Matériel : la croix, le bouton A et le buzzer de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Buttons
from steami import tone
import utime

steami_buttons = Buttons()


def note(frequence):
    if steami_buttons.is_pressed('A'):
        tone(int(2 * frequence), int(60))
    else:
        tone(int(frequence), int(60))


while True:
    if steami_buttons.is_pressed('UP'):
        note(262)
    elif steami_buttons.is_pressed('RIGHT'):
        note(294)
    elif steami_buttons.is_pressed('DOWN'):
        note(330)
    elif steami_buttons.is_pressed('LEFT'):
        note(349)
    utime.sleep_ms(50)
