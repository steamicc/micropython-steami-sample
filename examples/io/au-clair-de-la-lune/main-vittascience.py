"""IO : Au clair de la lune sur le buzzer, version en blocs Vittascience.

Même programme que `main.py` : joue les onze premières notes de « Au clair de la lune » (do, ré,
mi ; un temps dure 300 ms, avec 50 ms de silence entre deux notes), puis se termine. Il diffère de
`main.py` par l'écriture : chaque note est une petite liste, avec sa fréquence et son nombre de
temps.

Matériel : le buzzer de la carte, sur toutes les révisions. Aucun montage.

`tone(frequence, duree_ms)` lance la note et rend la main : la note s'arrête seule, d'où le
`sleep_ms()` qui attend la fin du temps.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import no_tone
from steami import tone
import utime

DO = 262
RE = 294
MI = 330

air = [
    [DO, 1],
    [DO, 1],
    [DO, 1],
    [RE, 1],
    [MI, 2],
    [RE, 2],
    [DO, 1],
    [MI, 1],
    [RE, 1],
    [RE, 1],
    [DO, 4],
]

try:
    for note in air:
        tone(int(note[0]), int(note[1] * 300 - 50))
        utime.sleep_ms(note[1] * 300)
finally:
    no_tone()
