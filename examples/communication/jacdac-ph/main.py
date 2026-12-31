"""Communication : module Jacdac pH Sensor.

Affiche chaque seconde le pH du liquide, de 0 à 14 : 7 est neutre, moins est acide, plus est basique.

Matériel : le module pH Sensor de Forward Education avec sa sonde, branché sur le connecteur Jacdac
de la carte. Seul le bout de la sonde va dans le liquide : garder les composants au sec. Sans le
module, le programme ne s'arrête pas : il affiche une ligne J01 et la mesure vaut `nan`.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.90.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import PhSensor

capteur = PhSensor()

while True:
    print('pH : {:.1f}'.format(capteur.ph()))
    sleep_ms(1000)
