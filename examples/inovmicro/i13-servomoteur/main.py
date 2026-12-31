"""Fiche I-Novmicro : animer avec un servomoteur.

D'après la fiche Animer avec un servomoteur du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Fait aller un servomoteur d'une butée à l'autre, avec une pause d'une seconde à chaque bout, sans
fin : 0°, puis 180°, puis 0°... Chaque angle s'écrit sur la console série (`mpremote`). À l'arrêt
(Ctrl-C), le servo revient au centre (90°) et y reste. Sans les modules, le programme tourne aussi :
il écrit les angles et une ligne J01.

Matériel : les modules Servo et Power du kit Jacdac B de KittenBot et un servomoteur.

Branchement : les deux modules sur le connecteur Jacdac de la carte, le servomoteur sur la sortie 1
du module Servo, le chargeur sur le module Power. Le connecteur de la carte ne fournit pas assez de
courant pour un servomoteur : sans le module Power, le programme affiche une ligne J05.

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

PAUSE = 1000  # millisecondes à chaque butée

servo = Servo(output=1)  # output=2 pour l'autre sortie


def regler_servo(angle):
    """Place le bras du servo à l'angle demandé (0 à 180 degrés)."""
    angle = max(0, min(180, angle))
    servo.set_angle(angle)
    print(angle)


try:
    while True:
        regler_servo(0)
        sleep_ms(PAUSE)
        regler_servo(180)
        sleep_ms(PAUSE)
finally:
    regler_servo(90)
