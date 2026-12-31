"""Communication : module Jacdac Haptic Output.

Fait vibrer le module quatre fois, de plus en plus fort. `vibrate()` n'attend pas la fin de la
vibration : le programme continue pendant ce temps.

Matériel : le module Haptic Output du kit Jacdac B de KittenBot, branché sur le connecteur Jacdac
de la carte. Sans le module, le programme ne s'arrête pas : il affiche une ligne J01.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import Haptic

vibreur = Haptic()

try:
    for force in (40, 60, 80, 100):
        print('Vibration à', force, '%')
        vibreur.vibrate(400, force)  # 400 ms
        sleep_ms(1000)
finally:
    vibreur.vibrate(0)
