"""Jauge de batterie : l'alarme de batterie faible, version en blocs.

Écrit comme les blocs le régénèrent. La LED rouge clignote à 20 % ou moins, et le buzzer sonne deux
fois à 5 % ou moins.

Matériel : la batterie, la LED et le buzzer de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Battery
from steami import Led
from steami import tone
import utime

steami_led = Led()
steami_battery = Battery()

while True:
    charge = steami_battery.percent()
    print('Charge : ' + str(charge) + ' %')
    if charge <= 20:
        steami_led.on(Led.RED)
        utime.sleep_ms(500)
        steami_led.off(Led.RED)
    if charge <= 5:
        for count in range(2):
            tone(int(1500), int(200))
            utime.sleep_ms(300)
    utime.sleep(1)
