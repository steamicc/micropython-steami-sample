"""Fiche I-Novmicro : fabriquer un thérémine, version en blocs Vittascience.

D'après la fiche Fabriquer un thérémine du wiki du LAB (I-Novmicro #2),
adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : la distance de la main
devant le capteur (entre 50 mm et 500 mm) fait varier la fréquence du buzzer entre 440 Hz
(La 4) et 880 Hz (La 5) ; hors plage, le buzzer reste silencieux. Le son est coupé à l'arrêt
(Ctrl-C).

Matériel : le capteur de distance et le buzzer de la carte, sur toutes les révisions.
Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Distance
from steami import no_tone
from steami import tone
import utime

steami_distance = Distance()

DIST_MIN = 50
DIST_MAX = 500
FREQ_MIN = 440
FREQ_MAX = 880


def map_val(val, in_min, in_max, out_min, out_max):
    rapport = (val - in_min) / (in_max - in_min)
    return int(out_min + rapport * (out_max - out_min))


print('Thérémine prêt. Bougez la main devant le capteur !')
try:
    while True:
        distance = steami_distance.read()
        if distance >= DIST_MIN and distance <= DIST_MAX:
            tone(int(map_val(distance, DIST_MIN, DIST_MAX, FREQ_MIN, FREQ_MAX)), int(0))
        else:
            no_tone()
        utime.sleep_ms(30)
finally:
    no_tone()
