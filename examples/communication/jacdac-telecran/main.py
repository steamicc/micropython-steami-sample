"""Communication : télécran Jacdac.

Le jouet à dessin, avec deux curseurs Jacdac identiques : l'un déplace le crayon de gauche à
droite, l'autre de haut en bas, et le trait reste sur l'écran. Le bouton carré efface le
dessin.

Les deux curseurs sont pareils : au démarrage, le programme demande de bouger celui qui servira
à l'horizontale, puis l'autre. `choose()` attache chaque objet au curseur que l'on a touché,
quel que soit l'ordre des modules sur le câble.

Matériel : deux modules Slider et un module Keycap Button de KittenBot, branchés sur le
connecteur Jacdac de la carte.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Screen
from steami_screen import DARK, WHITE, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, Slider  # noqa: E402

COTE = ecran.width * 7 // 10  # la feuille : le carré qui tient dans l'écran rond
GAUCHE = HAUT = (ecran.width - COTE) // 2


def consigne(sens):
    ecran.clear()
    ecran.title('TÉLÉCRAN')
    ecran.subtitle('Bouger le curseur', sens, color=WHITE)
    ecran.show()


def feuille_blanche():
    ecran.clear()
    ecran.rect(GAUCHE - 1, HAUT - 1, COTE + 2, COTE + 2, DARK)
    ecran.show()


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
        point = (GAUCHE + int(px * (COTE - 1) / 100), HAUT + int(py * (COTE - 1) / 100))
        if point != precedent:
            if precedent is None:
                ecran.pixel(point[0], point[1], YELLOW)
            else:
                ecran.line(precedent[0], precedent[1], point[0], point[1], YELLOW)
            ecran.show()
            precedent = point
    sleep_ms(20)
