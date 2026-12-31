"""Kit cybersécurité, chapitre 3 : premier programme, version en blocs Vittascience.

D'après le livret Kit cybersécurité de Vittascience, chapitre 3, CC BY-NC-SA.

Même programme que `main.py`, écrit comme les blocs le régénèrent (blocs Bluetooth
`steami.Radio` et bloc « faire défiler le texte »). Il se téléverse sur toutes les cartes :
le bouton A envoie la chaîne « Bonjour ! » aux autres cartes du groupe 0, et chaque chaîne
reçue défile sur l'écran. L'écran affiche le titre « Premier programme » et le nom radio de
la carte, avec les icônes d'activité radio en haut.

Matériel : une carte STeaMi (3 cartes pour voir l'échange).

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

def steami_radio_take(want):
    if not steami_radio_pending:
        heard = steami_radio.receive()
        if heard != None:
            steami_radio_pending.append(heard)
            steami_radio_seen.clear()
    if not steami_radio_pending:
        return None if want < 2 else (None, None)
    message = steami_radio_pending[0]
    if message[0] == 0:
        kind = 0
    elif message[0] == 3 and message[1] == '':
        kind = 3
    elif message[1]:
        kind = 2
    else:
        kind = 1
    if kind == want:
        steami_radio_pending.pop(0)
        return message[2] if want < 2 else (message[1], message[2])
    if kind not in steami_radio_asked or len([w for w in steami_radio_seen if w == want]) >= len([k for k in steami_radio_asked if k == want]):
        steami_radio_pending.pop(0)
    else:
        steami_radio_seen.append(want)
    return None if want < 2 else (None, None)

steami_radio_pending = []
steami_radio_asked = []
steami_radio_seen = []

steami_radio_asked.append(0)

message = 'Bonjour !'
steami_radio.set_group(0)
steami_screen.clear()
steami_screen.title('Premier programme')
steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
steami_screen.show()
steami_radio.show_activity(steami_screen)

while True:
    if steami_buttons.was_pressed('A'):
        steami_radio.send(str(message))
    stringData = steami_radio_take(0)
    if stringData != None:
        steami_screen.scroll(str(stringData))
    utime.sleep_ms(50)
