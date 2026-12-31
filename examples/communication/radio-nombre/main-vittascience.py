"""Communication : envoyer et recevoir un nombre par radio, version en blocs Vittascience.

Même programme que `main.py`, écrit comme les blocs le régénèrent avec les blocs `[Radio]`
(`steami.Radio`). Un appui sur le bouton A tire un nombre entier entre 1 et 6 et l'envoie aux
cartes du groupe 2 ; chaque carte affiche le nombre reçu sur l'écran et dans la console.

Le rectangle noir efface l'écran sauf la bande du haut, où la radio dessine ses icônes : « effacer
l'écran » effacerait aussi l'icône de réception.

Matériel : deux cartes STeaMi ou plus, équipées de la pile radio BLE HCI Layer.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Radio
from steami import Screen
from steami import Buttons
import random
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

steami_radio_asked.append(1)

steami_radio.set_group(2)
steami_screen.clear()
steami_screen.title('Dé radio')
steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
steami_screen.show()
steami_radio.show_activity(steami_screen)

while True:
    if steami_buttons.was_pressed('A'):
        de = random.randint(1, 6)
        print(str(de))
        steami_radio.send_value('', de)
    numberData = steami_radio_take(1)
    if numberData != None:
        print(str(numberData))
        steami_screen.rect(steami_screen.u(0), steami_screen.u(13), steami_screen.u(128), steami_screen.u(115), color=(0, 0, 0), fill=True)
        steami_screen.title('Dé radio')
        steami_screen.value(numberData, unit='')
        steami_screen.show()
    utime.sleep_ms(50)
