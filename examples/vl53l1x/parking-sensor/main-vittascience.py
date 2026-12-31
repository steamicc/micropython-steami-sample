"""Télémètre : le radar de recul, version en blocs.

Écrit comme les blocs le régénèrent. Le buzzer bipe de plus en plus vite quand un objet s'approche
à moins de 200 mm. La pause entre deux bips suit la distance.

Matériel : le télémètre et le buzzer de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Distance
from steami import no_tone
from steami import tone
import utime

steami_distance = Distance()

try:
    while True:
        distance = steami_distance.read()
        if distance > 0 and distance < 200:
            print('Distance : ' + str(distance) + ' mm')
            tone(int(1600), int(20))
            utime.sleep_ms(20 + 3 * distance)
        else:
            no_tone()
            utime.sleep_ms(50)
finally:
    no_tone()
