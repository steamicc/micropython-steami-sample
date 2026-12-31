"""I-Novmicro i16 : station météo, carte collectrice, version en blocs Vittascience.

Même programme que `main.py`, écrit comme les blocs le régénèrent.

La carte écoute le groupe 1. Elle reconnaît chaque mesure à son nom (`temp`, `hum` ou `pres`), garde
la dernière valeur de chacune et redessine l'écran : la température en grand, puis la pression et
l'humidité. Deux tirets remplacent une mesure qui n'est pas encore arrivée.

Les cartes émettrices ont le programme `i16-station-emettrice`.

Matériel : deux à quatre cartes STeaMi équipées de la pile radio BLE HCI Layer : une collectrice et
une à trois émettrices. Toutes les révisions de la carte.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Radio
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_radio = Radio()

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


def afficher():
    steami_screen.clear()
    steami_screen.title('Station')
    steami_screen.value(temperature, unit='°C')
    steami_screen.subtitle(str(pression) + ' hPa', str(humidite) + ' %')
    steami_screen.show()


temperature = '--'
humidite = '--'
pression = '--'
steami_radio.set_group(1)
afficher()

while True:
    name, value = steami_radio_take(2)
    if name != None:
        if name == 'temp':
            temperature = value
        elif name == 'hum':
            humidite = value
        elif name == 'pres':
            pression = value
        print(str(name) + ' = ' + str(value))
        afficher()
    utime.sleep_ms(50)
