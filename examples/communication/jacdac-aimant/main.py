"""Communication : module Jacdac Magnet Sensor.

Affiche la force du champ magnétique, en pourcentage (0 en dessous d'environ 12 %), deux fois par
seconde, et « Aimant ! » à chaque fois qu'un aimant s'approche, même pendant la pause. Ctrl-C
arrête le programme.

Matériel : le module Magnet Sensor du kit Jacdac A de KittenBot, branché sur le connecteur Jacdac
de la carte, et un aimant. Sans le module, le programme ne s'arrête pas : il affiche une ligne J01 et les mesures valent
`nan`.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import MagnetSensor

capteur = MagnetSensor()

while True:
    if capteur.was_detected():
        print('Aimant !')
    print('Force :', capteur.strength(), '%')
    sleep_ms(500)
