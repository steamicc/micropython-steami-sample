"""Fiche I-Novmicro : composer une mélodie (Tetris).

D'après la fiche Composer une mélodie du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM,
CC BY-SA 4.0.

Joue en boucle sur le buzzer le thème principal de Tetris (« Korobeïniki », air traditionnel
russe de 1861, popularisé par le jeu Nintendo en 1989), transposé une octave en dessous pour
mieux sonner sur le buzzer. Le son est coupé quand le programme s'arrête (Ctrl-C dans
la console).

Matériel : le buzzer de la carte, sur toutes les révisions. Aucun montage.

`tone(frequence, duree_ms)` lance la note et rend la main : la note s'arrête seule, d'où le
`sleep_ms()` qui attend la fin de sa durée. Un petit silence de 30 ms sépare deux notes.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import no_tone, tone

# Fréquences des notes en hertz (Hz). Le chiffre indique l'octave.
LA_3 = 220
SI_3 = 247
DO_4 = 262
RE_4 = 294
MI_4 = 330
FA_4 = 349
SOL_4 = 392
LA_4 = 440

# Durées en millisecondes (ms).
CROCHE = 250
NOIRE = 500

# fmt: off
partition = [
    (MI_4, NOIRE),
    (SI_3, CROCHE),
    (DO_4, CROCHE),
    (RE_4, NOIRE),
    (DO_4, CROCHE),
    (SI_3, CROCHE),
    (LA_3, NOIRE),
    (LA_3, CROCHE),
    (DO_4, CROCHE),
    (MI_4, NOIRE),
    (RE_4, CROCHE),
    (DO_4, CROCHE),
    (SI_3, NOIRE),
    (SI_3, CROCHE),
    (DO_4, CROCHE),
    (RE_4, NOIRE),
    (MI_4, NOIRE),
    (DO_4, NOIRE),
    (LA_3, NOIRE),
    (LA_3, NOIRE),
    (RE_4, NOIRE),
    (FA_4, CROCHE),
    (LA_4, CROCHE),
    (LA_4, CROCHE),
    (SOL_4, CROCHE),
    (FA_4, CROCHE),
    (MI_4, NOIRE),
    (DO_4, NOIRE),
    (MI_4, NOIRE),
    (RE_4, CROCHE),
    (DO_4, CROCHE),
    (SI_3, NOIRE),
    (SI_3, CROCHE),
]
# fmt: on


def jouer_note(frequence, duree_ms):
    """Joue une note à la fréquence demandée pendant duree_ms."""
    tone(frequence, duree_ms)
    sleep_ms(duree_ms)


try:
    while True:
        for frequence, duree in partition:
            jouer_note(frequence, duree)
            sleep_ms(30)  # petit silence entre deux notes
finally:
    no_tone()
