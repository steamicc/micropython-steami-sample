"""Communication : niveau à bulle Jacdac.

Une bulle bouge sur l'écran comme dans un niveau de maçon : elle va vers le côté le plus haut.
Poser le module sur une table, un livre ou un cadre, au bout de son câble : la bulle devient verte
quand la surface est horizontale, à 2 degrés près. L'écran affiche aussi l'inclinaison.

Matériel : le module Accelerometer du kit Jacdac B de KittenBot, branché sur le connecteur Jacdac
de la carte, et l'écran. Tenir le module dans le même sens que l'écran, texte lisible. Sans le
module, la bulle disparaît et l'écran le dit.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from math import atan2, degrees, sqrt
from time import sleep_ms

from steami import Screen
from steami_screen import GRAY, GREEN, LIGHT, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import Accelerometer  # noqa: E402

BORD = 0.5  # force, en g, qui envoie la bulle au bord : une pente de 30 degrés
HORIZONTAL = 2  # degrés

capteur = Accelerometer()
cx, cy = ecran.center
GRAND = ecran.u(34)  # rayon du cadran
BULLE = ecran.u(6)


def placer(x, y):
    """Le décalage de la bulle, en pixels, pour les forces x et y : vers le côté le plus haut."""
    dx, dy = -x / BORD, -y / BORD
    trop = max(1, sqrt(dx * dx + dy * dy))  # la bulle reste dans le cadran
    course = GRAND - BULLE
    return round(dx / trop * course), round(dy / trop * course)


def inclinaison(x, y, z):
    """L'angle entre le module et l'horizontale, en degrés."""
    return degrees(atan2(sqrt(x * x + y * y), abs(z)))


while True:
    x, y, z = capteur.read()
    ecran.clear()
    ecran.title('NIVEAU')
    ecran.circle(cx, cy, GRAND, GRAY)
    ecran.circle(cx, cy, BULLE + ecran.u(3), GRAY)
    if x != x:  # nan : le module est débranché
        ecran.subtitle('Module absent', color=LIGHT)
    else:
        angle = inclinaison(x, y, z)
        dx, dy = placer(x, y)
        ecran.circle(cx + dx, cy + dy, BULLE, GREEN if angle <= HORIZONTAL else YELLOW, fill=True)
        ecran.subtitle(str(round(angle)) + '°', color=LIGHT)
    ecran.show()
    sleep_ms(50)
