"""Microphone : la fréquence dominante.

Écrit environ quatre fois par seconde, sur la console série (`mpremote`), la fréquence du son
le plus fort entendu, en hertz :
  440 Hz
ou `son trop faible` quand le niveau est inférieur à 50 dB SPL (estimation sans étalonnage).
Boucle sans fin (Ctrl-C pour arrêter).

Matériel : le microphone PDM de la carte, sur toutes les révisions. Aucun montage. Si le
microphone ne répond pas, le programme écrit la cause.

`frequency()` analyse 512 échantillons (environ 35 ms) et rend `nan` quand le son est trop
faible.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

import math
from time import sleep_ms

from steami import Microphone

micro = Microphone()
if not micro.begin():
    print('Pas de microphone :', micro.error())

while True:
    hz = micro.frequency()  # nan sous 50 dB SPL
    if math.isnan(hz):
        print('son trop faible')
    else:
        print('{:.0f} Hz'.format(hz))
    sleep_ms(200)
