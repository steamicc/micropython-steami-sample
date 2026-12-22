"""IO : trois mélodies sur le buzzer, version en blocs Vittascience.

Même programme que `main.py` : une mélodie joyeuse (bouton A), triste (bouton B) ou épique (bouton
MENU). Il diffère de `main.py` par l'écriture : les notes sont des listes, la fonction `jouer` est
remplacée par une boucle et les boutons gardent le nom `steami_buttons`.

Matériel : le buzzer et les boutons A, B et MENU de la carte, sur toutes les révisions. Aucun
montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Buttons
from steami import no_tone
from steami import tone
import utime

JOYEUSE = [
    [523, 200],
    [659, 200],
    [784, 300],
    [659, 200],
    [784, 200],
    [880, 300],
    [0, 100],
    [784, 150],
    [880, 150],
    [988, 400],
    [0, 100],
    [880, 200],
    [784, 200],
    [659, 300],
]

TRISTE = [
    [659, 400],
    [0, 100],
    [587, 300],
    [0, 100],
    [523, 500],
    [0, 100],
    [494, 400],
    [523, 600],
    [0, 200],
    [440, 300],
    [392, 600],
    [0, 200],
    [440, 300],
]

EPIQUE = [
    [440, 100],
    [523, 100],
    [659, 200],
    [784, 200],
    [988, 300],
    [880, 100],
    [784, 100],
    [659, 200],
    [0, 100],
    [659, 100],
    [784, 100],
    [988, 300],
    [1047, 400],
    [988, 150],
    [880, 150],
    [784, 300],
]

steami_buttons = Buttons()

steami_buttons.begin()
print('A : joyeuse, B : triste, MENU : épique')

try:
    while True:
        melodie = []
        if steami_buttons.was_pressed('A'):
            print('Mélodie joyeuse')
            melodie = JOYEUSE
        if steami_buttons.was_pressed('B'):
            print('Mélodie triste')
            melodie = TRISTE
        if steami_buttons.was_pressed('MENU'):
            print('Mélodie épique')
            melodie = EPIQUE
        for note in melodie:
            if note[0] > 0:
                tone(int(note[0]), int(note[1]))
            utime.sleep_ms(note[1])
        utime.sleep_ms(10)
finally:
    no_tone()
