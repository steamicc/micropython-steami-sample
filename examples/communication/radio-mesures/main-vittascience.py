"""Communication : envoyer et recevoir des mesures nommées par radio, version en blocs.

Même programme que `main.py`, écrit comme les blocs le régénèrent avec les blocs `[Radio]`
(`steami.Radio`). Dans le groupe 3, le bouton A envoie la température sous le nom `temp` et le
bouton B envoie l'humidité sous le nom `hum` ; à la réception, la carte affiche la mesure avec
son unité sur l'écran et dans la console.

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
from steami import Temperature
from steami import Humidity
import utime

steami_screen = Screen()
steami_screen.begin()
steami_radio = Radio()
steami_buttons = Buttons()
steami_temperature = Temperature()
steami_humidity = Humidity()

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

steami_radio_asked.append(2)

steami_radio.set_group(3)
steami_screen.clear()
steami_screen.title('Mesures radio')
steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
steami_screen.show()
steami_radio.show_activity(steami_screen)

while True:
    if steami_buttons.was_pressed('A'):
        steami_radio.send_value('temp', round(steami_temperature.read(), 1))
    if steami_buttons.was_pressed('B'):
        steami_radio.send_value('hum', round(steami_humidity.read(), 1))
    name, value = steami_radio_take(2)
    if name != None:
        print(str(name) + ' : ' + str(value))
        if name == 'temp':
            steami_screen.rect(steami_screen.u(0), steami_screen.u(13), steami_screen.u(128), steami_screen.u(115), color=(0, 0, 0), fill=True)
            steami_screen.title('Température')
            steami_screen.value(value, unit='C')
            steami_screen.show()
        elif name == 'hum':
            steami_screen.rect(steami_screen.u(0), steami_screen.u(13), steami_screen.u(128), steami_screen.u(115), color=(0, 0, 0), fill=True)
            steami_screen.title('Humidité')
            steami_screen.value(value, unit='%')
            steami_screen.show()
    utime.sleep_ms(50)
