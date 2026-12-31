"""Fiche I-Novmicro : composer une mélodie (Super Mario Bros).

D'après la fiche Composer une mélodie du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM,
CC BY-SA 4.0.

Joue en boucle sur le buzzer l'ouverture du Ground Theme de Super Mario Bros (Koji Kondo,
1985). Le son est coupé quand le programme s'arrête (Ctrl-C dans la console).

Matériel : le buzzer de la carte, sur toutes les révisions. Aucun montage.

`tone(frequence, duree_ms)` lance la note et rend la main : la note s'arrête seule, d'où le
`sleep_ms()` qui attend la fin de sa durée. Une fréquence de 0 coupe le buzzer (silence). Un
petit silence de 30 ms sépare deux notes.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import no_tone, tone

# Fréquences des notes en hertz (Hz). 0 Hz est traité comme un silence par tone().
SILENCE = 0
SOL_4 = 392
DO_5 = 523
MI_5 = 659
SOL_5 = 784

# Durées en millisecondes (ms). Avec les 30 ms de silence entre deux notes, une croche prend
# 150 ms et une noire 300 ms : le tempo du jeu, 200 noires par minute.
CROCHE = 120
NOIRE = 270

# fmt: off
partition = [
    (MI_5, CROCHE),    (MI_5, CROCHE),    (SILENCE, CROCHE), (MI_5, CROCHE),
    (SILENCE, CROCHE), (DO_5, CROCHE),    (MI_5, CROCHE),    (SILENCE, CROCHE),
    (SOL_5, NOIRE),    (SILENCE, NOIRE),
    (SOL_4, NOIRE),    (SILENCE, NOIRE),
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
