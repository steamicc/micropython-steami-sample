"""Le détecteur de métaux, version en blocs.

Écrit comme les blocs le régénèrent. Mesure d'abord le champ au repos, loin de tout métal, puis
affiche l'écart sur une jauge. Au-dessus de 8 µT, un bip, d'autant plus aigu que l'écart est grand.

Matériel : le magnétomètre, l'écran et le buzzer de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import math
from steami import Magnetometer
from steami import Screen
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_magnetometer = Magnetometer()

print('Garder la carte loin de tout métal')
somme = 0
for count in range(20):
    somme = somme + steami_magnetometer.strength()
    utime.sleep_ms(100)
repos = somme / 20
print('Champ au repos : ' + str(round(repos, 1)) + ' uT')

while True:
    ecart = math.fabs(steami_magnetometer.strength() - repos)
    steami_screen.clear()
    steami_screen.gauge(min([ecart, 60]), 0, 60)
    steami_screen.value(round(ecart, 1), unit='uT')
    steami_screen.show()
    if ecart > 8:
        tone(int(800 + 35 * min([ecart, 60])), int(60))
    utime.sleep_ms(150)
