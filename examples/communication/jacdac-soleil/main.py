"""Communication : module Jacdac Solar Sensor.

Affiche deux fois par seconde la lumière reçue, de 0 (obscurité) à 100. Tourner le module vers la
fenêtre ou vers une lampe fait monter la valeur.

Matériel : le module Solar Sensor du Climate Action Kit de Forward Education, branché sur le
connecteur Jacdac de la carte. Sans le module, le programme ne s'arrête pas : il affiche une ligne
J01 et la mesure vaut `nan`.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.87.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import SolarSensor

capteur = SolarSensor()

while True:
    print('Lumière : {:.0f} %'.format(capteur.light_level()))
    sleep_ms(500)
