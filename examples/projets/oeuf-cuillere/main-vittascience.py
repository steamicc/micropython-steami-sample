"""Petit projet : la course à l'œuf, version en blocs.

Écrit comme les blocs le régénèrent. Tenir la carte à plat et marcher sans faire tomber l'œuf.
L'inclinaison change la vitesse, et la vitesse change la position. A lance une partie.

Matériel : l'accéléromètre, l'écran, le buzzer et le bouton A de la carte. Aucun montage, toutes
les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Accelerometer
from steami import Buttons
from steami import Screen
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()
steami_accelerometer = Accelerometer()


def dessiner(x, y, temps):
    steami_screen.clear()
    steami_screen.circle(
        steami_screen.u(64),
        steami_screen.u(64),
        steami_screen.u(54),
        color=(153, 153, 153),
        fill=False,
    )
    steami_screen.circle(
        steami_screen.u(64 + x), steami_screen.u(64 + y), steami_screen.u(8), fill=True
    )
    steami_screen.circle(
        steami_screen.u(64 + x),
        steami_screen.u(64 + y),
        steami_screen.u(4),
        color=(255, 255, 85),
        fill=True,
    )
    steami_screen.subtitle(str(temps) + ' s')
    steami_screen.show()


def accueil(record):
    steami_screen.clear()
    steami_screen.title('Oeuf')
    steami_screen.text('A : partir', at='CENTER')
    steami_screen.subtitle('Record ' + str(record) + ' s')
    steami_screen.show()


record = 0
while True:
    accueil(record)
    while steami_buttons.wait_for_press() != 'A':
        pass
    x = 0
    y = 0
    vx = 0
    vy = 0
    temps = 0
    debut = utime.ticks_ms()
    while x * x + y * y < 54 * 54:
        temps = int(utime.ticks_diff(utime.ticks_ms(), debut) / 1000)
        dessiner(x, y, temps)
        utime.sleep_ms(20)
        vx = (vx + 2 * steami_accelerometer.y()) * 0.97
        vy = (vy - 2 * steami_accelerometer.x()) * 0.97
        x = x + vx
        y = y + vy
    record = max([record, temps])
    print('Tenu ' + str(temps) + ' s, record ' + str(record) + ' s')
    tone(int(150), int(400))
    steami_screen.clear()
    steami_screen.title('Splash !', color=(255, 85, 85))
    steami_screen.value(temps, unit='s')
    steami_screen.show()
    utime.sleep(2)
