"""Fiche I-Novmicro : mesurer l'inclinaison, version en blocs Vittascience.

D'après la fiche Mesurer l'inclinaison du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : affiche l'orientation au centre
et les valeurs X, Y, Z en g toutes les 200 ms, et émet un bip quand la norme dépasse `SEUIL_CHOC`
(1,5 g). Le haut-parleur est coupé à l'arrêt (Ctrl-C).

Matériel : l'accéléromètre, l'écran et le haut-parleur de la carte, sur toutes les révisions. Aucun
montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Accelerometer
from steami import Screen
from steami import no_tone
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_accelerometer = Accelerometer()

SEUIL_CHOC = 1.5

try:
    while True:
        steami_screen.clear()
        steami_screen.title('Inclinaison')
        steami_screen.text(steami_accelerometer.orientation(), at='CENTER')
        steami_screen.subtitle(
            'X:' + str(round(steami_accelerometer.x(), 2)) + 'g',
            'Y:' + str(round(steami_accelerometer.y(), 2)) + 'g',
            'Z:' + str(round(steami_accelerometer.z(), 2)) + 'g',
        )
        steami_screen.show()
        if steami_accelerometer.strength() > SEUIL_CHOC:
            tone(int(880), int(80))
        utime.sleep_ms(200)
finally:
    no_tone()
