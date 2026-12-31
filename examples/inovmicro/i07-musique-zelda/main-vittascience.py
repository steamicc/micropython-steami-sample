"""Fiche I-Novmicro : composer une mélodie (The Legend of Zelda), version en blocs Vittascience.

D'après la fiche Composer une mélodie du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM,
CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : joue en boucle le thème
principal de The Legend of Zelda (Koji Kondo, 1986), transcrit sur 30 mesures en Sib majeur.
Le son est coupé à l'arrêt (Ctrl-C).

Matériel : le buzzer de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import no_tone
from steami import tone
import utime

SILENCE = 0
DO_4 = 262
RE_4 = 294
MI_BEMOL_4 = 311
FA_4 = 349
SOL_BEMOL_4 = 370
SOL_4 = 392
LA_BEMOL_4 = 415
LA_4 = 440
SI_BEMOL_4 = 466
DO_5 = 523
RE_BEMOL_5 = 554
RE_5 = 587
MI_BEMOL_5 = 622
MI_5 = 659
FA_5 = 698
SOL_BEMOL_5 = 740
SOL_5 = 784
LA_BEMOL_5 = 831
LA_5 = 880
SI_BEMOL_5 = 932
DO_6 = 1047
RE_BEMOL_6 = 1109

DOUBLE_CROCHE = 125
TRIOLET_CROCHE = 166
CROCHE = 250
DEUX_TRIOLETS_CROCHE = 332
CROCHE_POINTEE = 375
NOIRE = 500
NOIRE_POINTEE = 750
BLANCHE = 1000
BLANCHE_ET_CROCHE = 1250
BLANCHE_POINTEE = 1500
BLANCHE_POINTEE_ET_TRIOLET = 1666
BLANCHE_ET_NOIRE_POINTEE = 1750
RONDE = 2000

partition = [
    [SI_BEMOL_4, BLANCHE_ET_CROCHE],
    [FA_4, NOIRE],
    [SI_BEMOL_4, CROCHE],
    [LA_BEMOL_4, DOUBLE_CROCHE],
    [SOL_BEMOL_4, DOUBLE_CROCHE],
    [LA_4, BLANCHE_ET_NOIRE_POINTEE],
    [SI_BEMOL_4, BLANCHE_ET_CROCHE],
    [SOL_BEMOL_4, NOIRE],
    [SI_BEMOL_4, CROCHE],
    [LA_4, DOUBLE_CROCHE],
    [SOL_4, DOUBLE_CROCHE],
    [LA_4, BLANCHE_ET_NOIRE_POINTEE],
    [SILENCE, RONDE],
    [SILENCE, RONDE],
    [SI_BEMOL_4, CROCHE_POINTEE],
    [SILENCE, DOUBLE_CROCHE],
    [FA_4, NOIRE],
    [SILENCE, CROCHE],
    [SI_BEMOL_4, CROCHE_POINTEE],
    [DO_5, DOUBLE_CROCHE],
    [RE_5, DOUBLE_CROCHE],
    [MI_BEMOL_5, DOUBLE_CROCHE],
    [FA_5, CROCHE_POINTEE],
    [SILENCE, CROCHE],
    [DO_4, DOUBLE_CROCHE],
    [RE_4, DOUBLE_CROCHE],
    [MI_BEMOL_4, DOUBLE_CROCHE],
    [FA_4, CROCHE],
    [SILENCE, NOIRE_POINTEE],
    [SI_BEMOL_4, CROCHE_POINTEE],
    [SILENCE, DOUBLE_CROCHE],
    [FA_4, NOIRE],
    [SILENCE, CROCHE],
    [SI_BEMOL_4, CROCHE_POINTEE],
    [DO_5, DOUBLE_CROCHE],
    [RE_5, DOUBLE_CROCHE],
    [MI_BEMOL_5, DOUBLE_CROCHE],
    [FA_5, CROCHE_POINTEE],
    [SILENCE, CROCHE],
    [DO_4, DOUBLE_CROCHE],
    [RE_4, DOUBLE_CROCHE],
    [MI_BEMOL_4, DOUBLE_CROCHE],
    [FA_4, CROCHE],
    [SILENCE, NOIRE_POINTEE],
    [SI_BEMOL_4, NOIRE],
    [FA_4, NOIRE_POINTEE],
    [SI_BEMOL_4, CROCHE_POINTEE],
    [DO_5, DOUBLE_CROCHE],
    [RE_5, DOUBLE_CROCHE],
    [MI_BEMOL_5, DOUBLE_CROCHE],
    [FA_5, BLANCHE_POINTEE_ET_TRIOLET],
    [SOL_BEMOL_5, TRIOLET_CROCHE],
    [LA_BEMOL_5, TRIOLET_CROCHE],
    [SI_BEMOL_5, BLANCHE_POINTEE_ET_TRIOLET],
    [LA_BEMOL_5, TRIOLET_CROCHE],
    [SOL_BEMOL_5, TRIOLET_CROCHE],
    [LA_BEMOL_5, DEUX_TRIOLETS_CROCHE],
    [SOL_BEMOL_5, TRIOLET_CROCHE],
    [FA_5, BLANCHE_POINTEE],
    [MI_BEMOL_5, CROCHE_POINTEE],
    [FA_5, DOUBLE_CROCHE],
    [SOL_BEMOL_5, BLANCHE],
    [FA_5, CROCHE],
    [MI_BEMOL_5, CROCHE],
    [RE_BEMOL_5, CROCHE_POINTEE],
    [MI_BEMOL_5, DOUBLE_CROCHE],
    [FA_5, BLANCHE],
    [MI_BEMOL_5, CROCHE],
    [RE_5, CROCHE],
    [DO_5, CROCHE_POINTEE],
    [RE_5, DOUBLE_CROCHE],
    [MI_5, BLANCHE],
    [SOL_5, NOIRE],
    [FA_5, CROCHE],
    [FA_4, BLANCHE_ET_NOIRE_POINTEE],
    [SI_BEMOL_4, NOIRE],
    [FA_4, NOIRE_POINTEE],
    [SI_BEMOL_4, CROCHE_POINTEE],
    [DO_5, DOUBLE_CROCHE],
    [RE_5, DOUBLE_CROCHE],
    [MI_BEMOL_5, DOUBLE_CROCHE],
    [FA_5, BLANCHE_POINTEE_ET_TRIOLET],
    [SOL_BEMOL_5, TRIOLET_CROCHE],
    [LA_BEMOL_5, TRIOLET_CROCHE],
    [SI_BEMOL_5, BLANCHE_POINTEE],
    [RE_BEMOL_6, NOIRE],
    [DO_6, NOIRE],
    [LA_5, BLANCHE],
    [FA_5, NOIRE],
    [SOL_BEMOL_5, BLANCHE_POINTEE],
    [SI_BEMOL_5, NOIRE],
    [LA_5, NOIRE],
    [FA_5, BLANCHE_POINTEE],
    [SOL_BEMOL_5, BLANCHE_POINTEE],
    [SI_BEMOL_5, NOIRE],
    [LA_5, NOIRE],
    [FA_5, BLANCHE],
    [RE_5, NOIRE],
    [MI_BEMOL_5, BLANCHE_POINTEE],
    [SOL_BEMOL_5, NOIRE],
    [FA_5, NOIRE],
    [RE_BEMOL_5, BLANCHE],
    [SI_BEMOL_4, NOIRE],
    [DO_5, CROCHE_POINTEE],
    [RE_5, DOUBLE_CROCHE],
    [MI_5, BLANCHE],
    [SOL_5, NOIRE],
    [FA_5, CROCHE],
    [FA_4, BLANCHE_ET_NOIRE_POINTEE],
]

try:
    while True:
        for note in partition:
            tone(int(note[0]), int(note[1]))
            utime.sleep_ms(note[1])
            utime.sleep_ms(30)
finally:
    no_tone()
