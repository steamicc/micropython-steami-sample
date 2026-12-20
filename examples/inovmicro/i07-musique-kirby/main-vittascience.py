"""Fiche I-Novmicro : composer une mélodie (Kirby's Dream Land), version en blocs Vittascience.

D'après la fiche Composer une mélodie du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM,
CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : joue en boucle le thème
Green Greens de Kirby's Dream Land (Jun Ishikawa, 1992). Le son est coupé à l'arrêt (Ctrl-C).

Matériel : le buzzer de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import no_tone
from steami import tone
import utime

DO_5 = 523
RE_5 = 587
MI_5 = 659
FA_5 = 698
SOL_5 = 784
LA_5 = 880
SI_5 = 988

CROCHE = 250
NOIRE = 500

partition = [
    [DO_5, CROCHE],
    [MI_5, CROCHE],
    [SOL_5, CROCHE],
    [MI_5, CROCHE],
    [DO_5, CROCHE],
    [MI_5, CROCHE],
    [SOL_5, NOIRE],
    [DO_5, CROCHE],
    [FA_5, CROCHE],
    [LA_5, CROCHE],
    [FA_5, CROCHE],
    [DO_5, CROCHE],
    [FA_5, CROCHE],
    [LA_5, NOIRE],
    [RE_5, CROCHE],
    [SOL_5, CROCHE],
    [SI_5, CROCHE],
    [SOL_5, CROCHE],
    [RE_5, CROCHE],
    [SOL_5, CROCHE],
    [SI_5, NOIRE],
]

try:
    while True:
        for note in partition:
            tone(int(note[0]), int(note[1]))
            utime.sleep_ms(note[1])
            utime.sleep_ms(30)
finally:
    no_tone()
