"""Communication : lumière et anneau Jacdac.

Plus le module Light Sensor reçoit de lumière, plus le module RGB Ring est bleu. Ctrl-C arrête
le programme et éteint l'anneau.

Matériel : les modules Light Sensor et RGB Ring du kit Jacdac A de KittenBot, branchés sur le
connecteur Jacdac de la carte. Sans le capteur, la lumière vaut `nan` et l'anneau ne change
pas.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import LightSensor, RgbRing

capteur = LightSensor()
anneau = RgbRing()

try:
    while True:
        # Sans le capteur, light_level() vaut nan et fill() ne fait rien.
        anneau.fill((0, 0, capteur.light_level() * 255 / 100))
        sleep_ms(100)
finally:
    anneau.clear()
