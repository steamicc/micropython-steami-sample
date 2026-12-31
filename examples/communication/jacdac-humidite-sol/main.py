"""Communication : module Jacdac Moisture Sensor.

Affiche chaque seconde l'humidité du sol, de 0 (sec) à 100 (mouillé). C'est l'échelle du capteur,
pas une quantité d'eau : comparer des mesures faites dans la même terre.

Matériel : le module Moisture Sensor du Climate Action Kit de Forward Education, branché sur le
connecteur Jacdac de la carte. Seule la sonde va dans la terre ou dans l'eau : garder les composants
au sec. Sans le module, le programme ne s'arrête pas : il affiche une ligne J01 et la mesure vaut
`nan`.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.87.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import MoistureSensor

capteur = MoistureSensor()

while True:
    print('Humidité du sol : {:.0f} %'.format(capteur.moisture()))
    sleep_ms(1000)
