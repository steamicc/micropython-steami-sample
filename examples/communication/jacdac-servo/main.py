"""Communication : module Jacdac Servo.

Fait tourner le servo branché sur la sortie 1 du module : 0, 90, 180 puis 90 degrés, trois fois.

Matériel : les modules Servo et Power du kit Jacdac B de KittenBot, branchés sur le connecteur
Jacdac de la carte, et un servo sur la sortie 1. Le module demande plus de courant que le
connecteur de la carte n'en donne : brancher aussi le module Power du kit, avec son chargeur. Sans
lui, le programme affiche une ligne J05.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import Servo

servo = Servo(output=1)  # output=2 pour l'autre sortie

for _ in range(3):
    for angle in (0, 90, 180, 90):
        print('Angle :', angle)
        servo.set_angle(angle)
        sleep_ms(1000)
