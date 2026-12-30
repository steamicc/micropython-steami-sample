"""I-Novmicro i16 : station météo, carte émettrice, version en blocs Vittascience.

Même programme que `main.py`, écrit comme les blocs le régénèrent.

Une carte mesure la température, l'arrondit à l'unité et l'envoie par radio sous le nom `temp`, dans
le groupe 1. Elle attend ensuite entre 4 et 6 secondes, au hasard : deux émettrices ne parlent ainsi
pas toujours en même temps. L'écran montre la dernière mesure envoyée et le nom radio de la carte.

Les deux autres émettrices de la station ont le même programme, avec un autre capteur et un autre
nom : `Humidity` et `hum`, `Pressure` et `pres`. La carte collectrice a le programme
`i16-station-collectrice`.

Matériel : deux à quatre cartes STeaMi équipées de la pile radio BLE HCI Layer : une collectrice et
une à trois émettrices. Toutes les révisions de la carte.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Radio
from steami import Screen
from steami import Temperature
import random
import utime

steami_screen = Screen()
steami_screen.begin()
steami_radio = Radio()
steami_temperature = Temperature()

steami_radio.set_group(1)
steami_radio.show_activity(steami_screen)

while True:
    mesure = round(steami_temperature.read())
    steami_screen.clear()
    steami_screen.title('Émettrice')
    steami_screen.value(mesure, label='temp')
    steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
    steami_screen.show()
    steami_radio.send_value('temp', mesure)
    print('Envoi temp = ' + str(mesure))
    utime.sleep_ms(random.randint(4000, 6000))
