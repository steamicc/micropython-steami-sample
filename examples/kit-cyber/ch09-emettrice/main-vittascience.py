"""Kit cybersécurité, chapitre 9 : carte émettrice, version en blocs Vittascience.

D'après le livret Kit cybersécurité de Vittascience, chapitre 9, CC BY-NC-SA.

Carte émettrice : elle n'envoie plus le mot de passe mais son empreinte, calculée par la fonction
`simple_hash` : le texte part de 12345678 ; pour chaque caractère, on ajoute son code (`ord`),
on multiplie par 37 et on garde le reste de la division par 100000000. `pad` complète le résultat
à 8 chiffres avec des zéros devant. Le bouton A envoie l'empreinte de `password` (`77323989`), le
bouton B celle de `NIMPORTE QUOI` (`74364386`). La carte coffre-fort compare l'empreinte reçue à
celle qu'elle garde. L'écran affiche le titre « Émettrice » et le nom radio de la carte, avec les
icônes d'activité radio en haut.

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

def pad(number):
    s = str(number)
    while len(s) < 8:
        s = '0' + str(s)
    return s

def simple_hash(message):
    h = 12345678
    for c in message:
        h = h + ord(c)
        h = h * 37
        h = h % 100000000
    return pad(h)

steami_radio.set_group(0)
steami_screen.clear()
steami_screen.title('Émettrice')
steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
steami_screen.show()
steami_radio.show_activity(steami_screen)

while True:
    if steami_buttons.was_pressed('A'):
        steami_radio.send(str(simple_hash('password')))
    if steami_buttons.was_pressed('B'):
        steami_radio.send(str(simple_hash('NIMPORTE QUOI')))
    utime.sleep_ms(50)
