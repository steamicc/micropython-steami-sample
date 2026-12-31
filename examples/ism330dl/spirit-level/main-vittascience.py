"""Accéléromètre : le niveau à bulle, version en blocs.

Écrit comme les blocs le régénèrent. La bulle se déplace selon l'inclinaison, et la LED s'allume en
vert quand la carte est à plat. Sans la mesure du zéro que `main.py` fait au départ.

Matériel : l'accéléromètre, l'écran et la LED de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import math
from steami import Accelerometer
from steami import Led
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_accelerometer = Accelerometer()
steami_led = Led()

while True:
    ax = steami_accelerometer.x()
    ay = steami_accelerometer.y()
    if math.fabs(ax) < 0.05 and math.fabs(ay) < 0.05:
        steami_led.on(Led.GREEN)
    else:
        steami_led.off(Led.GREEN)
    steami_screen.clear()
    steami_screen.rect(
        steami_screen.u(54),
        steami_screen.u(54),
        steami_screen.u(20),
        steami_screen.u(20),
        color=(153, 153, 153),
        fill=False,
    )
    steami_screen.circle(
        steami_screen.u(64 - 50 * ay), steami_screen.u(64 + 50 * ax), steami_screen.u(8), fill=True
    )
    steami_screen.show()
    utime.sleep_ms(20)
