"""Microphone : la fréquence dominante, version en blocs Vittascience.

Le programme de la page Blocs du wiki. Il diffère de `main.py` : la console écrit chaque
seconde (et non quatre fois par seconde) la valeur brute de `frequency()`, sans « Hz » ni
message `son trop faible` : sous 50 dB SPL, la valeur est `nan`.

Matériel : le microphone PDM de la carte, sur toutes les révisions. Avec un son pur de 1000 Hz
joué à côté, la console écrit environ 1000.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Microphone
import utime

steami_microphone = Microphone()

while True:
    print(str(steami_microphone.frequency()))
    utime.sleep(1)
