"""Fiche I-Novmicro : composer une mélodie (Super Mario Bros), version en blocs Vittascience.

D'après la fiche Composer une mélodie du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM,
CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : joue en boucle l'ouverture
du Ground Theme de Super Mario Bros (Koji Kondo, 1985). Le son est coupé à l'arrêt (Ctrl-C).

Matériel : le buzzer de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import no_tone
from steami import tone
import utime

SILENCE = 0
SOL_4 = 392
DO_5 = 523
MI_5 = 659
SOL_5 = 784

CROCHE = 120
NOIRE = 270

partition = [
    [MI_5, CROCHE],
    [MI_5, CROCHE],
    [SILENCE, CROCHE],
    [MI_5, CROCHE],
    [SILENCE, CROCHE],
    [DO_5, CROCHE],
    [MI_5, CROCHE],
    [SILENCE, CROCHE],
    [SOL_5, NOIRE],
    [SILENCE, NOIRE],
    [SOL_4, NOIRE],
    [SILENCE, NOIRE],
]

try:
    while True:
        for note in partition:
            tone(int(note[0]), int(note[1]))
            utime.sleep_ms(note[1])
            utime.sleep_ms(30)
finally:
    no_tone()
