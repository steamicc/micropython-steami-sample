"""Fiche I-Novmicro : composer une mélodie (Tetris), version en blocs Vittascience.

D'après la fiche Composer une mélodie du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM,
CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : joue en boucle le thème
principal de Tetris (« Korobeïniki », air traditionnel russe de 1861, popularisé par le jeu
Nintendo en 1989). Le son est coupé à l'arrêt (Ctrl-C).

Matériel : le buzzer de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import no_tone
from steami import tone
import utime

LA_3 = 220
SI_3 = 247
DO_4 = 262
RE_4 = 294
MI_4 = 330
FA_4 = 349
SOL_4 = 392
LA_4 = 440

CROCHE = 250
NOIRE = 500

partition = [
    [MI_4, NOIRE],
    [SI_3, CROCHE],
    [DO_4, CROCHE],
    [RE_4, NOIRE],
    [DO_4, CROCHE],
    [SI_3, CROCHE],
    [LA_3, NOIRE],
    [LA_3, CROCHE],
    [DO_4, CROCHE],
    [MI_4, NOIRE],
    [RE_4, CROCHE],
    [DO_4, CROCHE],
    [SI_3, NOIRE],
    [SI_3, CROCHE],
    [DO_4, CROCHE],
    [RE_4, NOIRE],
    [MI_4, NOIRE],
    [DO_4, NOIRE],
    [LA_3, NOIRE],
    [LA_3, NOIRE],
    [RE_4, NOIRE],
    [FA_4, CROCHE],
    [LA_4, CROCHE],
    [LA_4, CROCHE],
    [SOL_4, CROCHE],
    [FA_4, CROCHE],
    [MI_4, NOIRE],
    [DO_4, NOIRE],
    [MI_4, NOIRE],
    [RE_4, CROCHE],
    [DO_4, CROCHE],
    [SI_3, NOIRE],
    [SI_3, CROCHE],
]

try:
    while True:
        for note in partition:
            tone(int(note[0]), int(note[1]))
            utime.sleep_ms(note[1])
            utime.sleep_ms(30)
finally:
    no_tone()
