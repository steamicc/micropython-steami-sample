"""IO : entrée analogique, version en blocs.

Lit chaque seconde la tension de la broche P0, convertie en volts à partir d'une valeur sur 12
bits (0 à 4095 pour 0 à 3,3 V), et l'écrit sur la console série (`mpremote`). Contrairement à
`main.py`, la broche est P0, la lecture passe par `pyb.ADC` et la boucle ne s'arrête pas
(Ctrl-C pour arrêter).

Matériel : une tension entre 0 et 3,3 V sur la broche P0, par exemple le curseur d'un
potentiomètre dont les extrémités sont reliées à 3V3 et à GND. Une broche qui n'est reliée à rien
donne une valeur qui flotte. Ne jamais dépasser 3,3 V sur une broche.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

import pyb

p0 = pyb.ADC('P0')

while True:
    print(str(p0.read() / 4096 * 3.3))
    sleep(1)
