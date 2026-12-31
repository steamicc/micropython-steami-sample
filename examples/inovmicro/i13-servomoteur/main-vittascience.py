"""Fiche I-Novmicro : animer avec un servomoteur, version en blocs Vittascience.

D'après la fiche Animer avec un servomoteur du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : le servomoteur va de 0° à 180°
avec une pause d'une seconde à chaque bout, sans fin, et chaque angle s'écrit sur la console. À
l'arrêt (Ctrl-C), il revient au centre (90°) et y reste.

Matériel : les modules Servo et Power du kit Jacdac B de KittenBot et un servomoteur.

Branchement : les deux modules sur le connecteur Jacdac de la carte, le servomoteur sur la sortie 1
du module Servo, le chargeur sur le module Power. Le connecteur de la carte ne fournit pas assez de
courant pour un servomoteur : sans le module Power, le programme affiche une ligne J05.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`. L'éditeur
Vittascience l'installe lui-même.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from jacdac import Servo
import utime

jacdac_servo_1 = Servo(output=1)

try:
    while True:
        jacdac_servo_1.set_angle(0)
        print(str(0))
        utime.sleep_ms(1000)
        jacdac_servo_1.set_angle(180)
        print(str(180))
        utime.sleep_ms(1000)
finally:
    jacdac_servo_1.set_angle(90)
    print(str(90))
