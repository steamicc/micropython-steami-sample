"""Activité « Servo : balayage » : un servomoteur de 0° à 180° puis retour.

Balaie un servomoteur de 0° à 180° par pas de 10° (une pause de 0,3 s entre deux angles), revient à
0°, puis le ramène au centre (90°), où il reste. Chaque angle s'affiche sur la console série
(`mpremote`). Le balayage se joue une fois ; relancer le programme, ou appuyer sur RESET, pour le
rejouer.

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

from time import sleep

from jacdac import Servo

PAS_DEGRES = 10
PAUSE_S = 0.3  # entre deux angles

servo = Servo(output=1)  # output=2 pour l'autre sortie


def aller_a(angle):
    """Règle le servo sur un angle et l'affiche."""
    servo.set_angle(angle)
    print(f'Angle : {angle:3d}°')
    sleep(PAUSE_S)


print('Balayage aller, de 0° à 180°')
for angle in range(0, 181, PAS_DEGRES):
    aller_a(angle)

print('Balayage retour, de 180° à 0°')
for angle in range(180, -1, -PAS_DEGRES):
    aller_a(angle)

print('Retour au centre')
aller_a(90)
print('Balayage terminé')
