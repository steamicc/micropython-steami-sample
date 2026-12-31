"""Télémètre : l'alarme de proximité, version en blocs.

Écrit comme les blocs le régénèrent. Le buzzer sonne tant qu'un objet est à moins de 200 mm, et sa
note monte quand l'objet s'approche.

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
        print('Distance : ' + str(distance) + ' mm')
        if distance > 0 and distance < 200:
            tone(int(1500 - 5 * distance), int(0))
        else:
            no_tone()
        utime.sleep_ms(50)
finally:
    no_tone()
