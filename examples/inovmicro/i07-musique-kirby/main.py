"""Fiche I-Novmicro : composer une mélodie (Kirby's Dream Land).

D'après la fiche Composer une mélodie du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM,
CC BY-SA 4.0.

Joue en boucle sur le buzzer le thème Green Greens de Kirby's Dream Land (Jun Ishikawa, 1992).
Le son est coupé quand le programme s'arrête (Ctrl-C dans la console).

Matériel : le buzzer de la carte, sur toutes les révisions. Aucun montage.

`tone(frequence, duree_ms)` lance la note et rend la main : la note s'arrête seule, d'où le
`sleep_ms()` qui attend la fin de sa durée. Un petit silence de 30 ms sépare deux notes.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import no_tone, tone

# Fréquences des notes en hertz (Hz).
DO_5 = 523
RE_5 = 587
MI_5 = 659
FA_5 = 698
SOL_5 = 784
LA_5 = 880
SI_5 = 988

# Durées en millisecondes (ms).
CROCHE = 250
NOIRE = 500

# fmt: off
partition = [
    (DO_5, CROCHE), (MI_5, CROCHE), (SOL_5, CROCHE), (MI_5, CROCHE),
    (DO_5, CROCHE), (MI_5, CROCHE), (SOL_5, NOIRE),
    (DO_5, CROCHE), (FA_5, CROCHE), (LA_5, CROCHE), (FA_5, CROCHE),
    (DO_5, CROCHE), (FA_5, CROCHE), (LA_5, NOIRE),
    (RE_5, CROCHE), (SOL_5, CROCHE), (SI_5, CROCHE), (SOL_5, CROCHE),
    (RE_5, CROCHE), (SOL_5, CROCHE), (SI_5, NOIRE),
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
