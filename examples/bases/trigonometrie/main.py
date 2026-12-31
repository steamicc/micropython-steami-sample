"""Bases de Python : cosinus et sinus.

Fait tourner une aiguille sur l'écran rond, un tour par minute. Pour un angle donné, le cosinus
donne la position horizontale sur un cercle, le sinus la position verticale.

Les angles sont en radians : `radians()` convertit les degrés. Sur l'écran, y augmente vers le
bas : l'aiguille tourne donc dans le sens d'une montre. Retirer 90 degrés la fait partir du haut.

Pour aller plus loin : ajouter une deuxième aiguille, douze fois plus lente.

Matériel : l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from math import cos, radians, sin
from time import sleep

from steami import Screen
from steami_screen import GRAY, YELLOW

ecran = Screen()
ecran.begin()
cx, cy = ecran.center
rayon = ecran.radius


def point(degres, longueur):
    angle = radians(degres - 90)
    return int(cx + longueur * cos(angle)), int(cy + longueur * sin(angle))


secondes = 0
while True:
    ecran.clear()
    for heure in range(12):
        x, y = point(heure * 30, rayon * 0.9)
        ecran.circle(x, y, rayon // 30, GRAY, fill=True)
    x, y = point(secondes * 6, rayon * 0.75)
    ecran.line(cx, cy, x, y, YELLOW)
    ecran.show()
    secondes = (secondes + 1) % 60
    sleep(1)
