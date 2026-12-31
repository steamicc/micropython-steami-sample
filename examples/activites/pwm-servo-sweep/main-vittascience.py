"""Servo : balayage, version en blocs Vittascience.

Le programme de la page Blocs du wiki. Comme `main.py`, il balaie un servomoteur de 0° à 180° par
pas de 10° (0,3 s entre deux angles), revient à 0°, puis le ramène au centre (90°), et écrit chaque
angle dans la console.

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

for angle in range(0, 181, 10):
    jacdac_servo_1.set_angle(angle)
    print(str(angle))
    utime.sleep(0.3)
for angle in range(180, -1, -10):
    jacdac_servo_1.set_angle(angle)
    print(str(angle))
    utime.sleep(0.3)
jacdac_servo_1.set_angle(90)
