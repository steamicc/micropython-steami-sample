"""Communication : télécran Jacdac.

Le jouet à dessin, avec deux curseurs Jacdac identiques : l'un déplace le crayon de gauche à
droite, l'autre de haut en bas, et le trait reste sur l'écran. La feuille est tout l'écran rond :
au bord, le crayon suit le cercle. Le bouton carré efface le dessin.

Le programme n'envoie à l'écran (`show_rows()`) que les lignes du nouveau trait : une image
complète prend 74 ms environ sur la V1c, et le crayon serait en retard sur la main.

Les deux curseurs sont pareils : au démarrage, le programme demande de bouger celui qui servira
à l'horizontale, puis l'autre. `choose()` attache chaque objet au curseur que l'on a touché,
quel que soit l'ordre des modules sur le câble.

Matériel : deux modules Slider et un module Keycap Button de KittenBot, branchés sur le
connecteur Jacdac de la carte.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.82.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme ; Ctrl-] quitte mpremote.
"""

from math import sqrt
from time import sleep_ms

from steami import Screen
from steami_screen import DARK, WHITE, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, Slider  # noqa: E402

CENTRE = ecran.width // 2
RAYON = CENTRE - 3  # la feuille : tout l'écran rond, à l'intérieur de son bord


def consigne(sens):
    ecran.clear()
    ecran.title('TÉLÉCRAN')
    ecran.subtitle('Bouger le curseur', sens, color=WHITE)
    ecran.show()


def feuille_blanche():
    ecran.clear()
    ecran.circle(CENTRE, CENTRE, CENTRE - 1, DARK)
    ecran.show()


def placer(px, py):
    """La place du crayon, en pixels, pour deux positions de 0 à 100."""
    x = int((px - 50) * RAYON / 50)
    y = int((py - 50) * RAYON / 50)
    bord = int(sqrt(RAYON**2 - x**2))  # la moitié de la hauteur du disque, à cette place
    return CENTRE + x, CENTRE + max(-bord, min(bord, y))


consigne('horizontal')
horizontal = Slider.choose('Bouger le curseur horizontal')
consigne('vertical')
vertical = Slider.choose('Bouger le curseur vertical')
bouton = KeycapButton()

feuille_blanche()
precedent = None
while True:
    if bouton.was_pressed():
        feuille_blanche()
        precedent = None
    px, py = horizontal.position(), vertical.position()
    if px == px and py == py:  # nan si un curseur est débranché
        point = placer(px, py)
        if point != precedent:
            if precedent is None:
                precedent = point
            ecran.line(precedent[0], precedent[1], point[0], point[1], YELLOW)
            haut = min(precedent[1], point[1])
            ecran.show_rows(haut, abs(point[1] - precedent[1]) + 1)
            precedent = point
    sleep_ms(5)
