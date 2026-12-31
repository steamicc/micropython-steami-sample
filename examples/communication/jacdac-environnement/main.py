"""Communication : module Jacdac Env Sensor.

Affiche la température et l'humidité de l'air toutes les deux secondes. Souffler doucement sur le
module fait monter l'humidité.

Matériel : le module Env Sensor du kit Jacdac B de KittenBot, branché sur le connecteur Jacdac de
la carte. Sans le module, le programme ne s'arrête pas : il affiche une ligne J01 et les mesures
valent `nan`.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import EnvSensor

capteur = EnvSensor()

while True:
    print('{:.1f} °C  {:.0f} %'.format(capteur.temperature(), capteur.humidity()))
    sleep_ms(2000)
