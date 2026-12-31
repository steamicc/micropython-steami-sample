"""IO : Au clair de la lune sur le buzzer.

Joue les onze premières notes de « Au clair de la lune » sur le buzzer de la carte (do, ré,
mi ; un temps dure 300 ms, avec 50 ms de silence entre deux notes), puis le programme se
termine. Le buzzer est coupé aussi en cas d'interruption (Ctrl-C).

Matériel : le buzzer de la carte, sur toutes les révisions. Aucun montage.

`tone(frequence, duree_ms)` lance la note et rend la main : la note s'arrête seule, d'où le
`sleep_ms()` qui attend la fin du temps.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import no_tone, tone

DO, RE, MI = 262, 294, 330  # fréquences en hertz
AIR = (DO, DO, DO, RE, MI, RE, DO, MI, RE, RE, DO)  # Au clair de la lune
DUREES = (1, 1, 1, 1, 2, 2, 1, 1, 1, 1, 4)  # durées en temps de 300 ms

try:
    for note, temps in zip(AIR, DUREES):
        tone(note, temps * 300 - 50)  # s'arrête seul, 50 ms avant la fin du temps
        sleep_ms(temps * 300)  # 50 ms de silence entre deux notes
finally:
    no_tone()
