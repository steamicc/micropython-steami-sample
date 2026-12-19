"""Communication : mélangeur de couleurs Jacdac.

Fabriquer une couleur avec ses trois composantes, comme un écran ou une LED : un curseur dose le
rouge, l'autre le vert, et le bouton rotatif le bleu (20 crans de 0 à 255). L'anneau de LED
montre la couleur obtenue, et l'écran les trois doses, en barres et en nombres de 0 à 255.
Essayer rouge + vert, vert + bleu, les trois à fond…

L'écran de la carte n'a que 16 couleurs : il montre les doses, l'anneau montre le mélange.

Au démarrage, le programme demande de bouger le curseur du rouge, puis celui du vert : `choose()`
attache chaque objet au curseur que l'on a touché.

Matériel : deux modules Slider, un module Rotary Button et le module RGB Ring de KittenBot,
branchés sur le connecteur Jacdac de la carte.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote mount . run main.py`. Ctrl-C arrête le
programme et éteint l'anneau.
"""

from time import sleep_ms

from steami import Screen
from steami_screen import BLUE, GREEN, RED, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import RgbRing, RotaryButton, Slider  # noqa: E402

LARGEUR = ecran.width // 2  # longueur d'une barre pleine (255)
HAUTEUR = ecran.height // 12


def consigne(quoi):
    ecran.clear()
    ecran.title('MÉLANGEUR')
    ecran.subtitle('Bouger le curseur', quoi, color=WHITE)
    ecran.show()


def afficher(doses):
    ecran.clear()
    ecran.title('MÉLANGEUR')
    x = (ecran.width - LARGEUR) // 2
    for ligne, (dose, couleur) in enumerate(zip(doses, (RED, GREEN, BLUE))):
        y = ecran.height // 3 + ligne * 2 * HAUTEUR
        ecran.rect(x, y, LARGEUR, HAUTEUR, couleur)
        ecran.rect(x, y, LARGEUR * dose // 255, HAUTEUR, couleur, fill=True)
        ecran.text(str(dose), (x + LARGEUR + 6, y), WHITE)
    ecran.subtitle("Couleur sur l'anneau", color=WHITE)
    ecran.show()


consigne('du rouge')
rouge = Slider.choose('Bouger le curseur du rouge')
consigne('du vert')
vert = Slider.choose('Bouger le curseur du vert')
molette = RotaryButton()
anneau = RgbRing()

doses = [0, 0, 0]
bleu = 0  # en crans, de 0 à 20
precedent = molette.position()
affiche = None
try:
    while True:
        for numero, curseur in enumerate((rouge, vert)):
            position = curseur.position()
            if position == position:  # nan si le curseur est débranché
                doses[numero] = int(position * 255 / 100)
        crans = molette.position()
        if crans == crans and precedent == precedent:
            bleu = max(0, min(20, bleu + crans - precedent))  # bloqué à 0 et à 20
        precedent = crans
        doses[2] = int(bleu) * 255 // 20
        if tuple(d // 8 for d in doses) != affiche:  # assez changé pour redessiner
            affiche = tuple(d // 8 for d in doses)
            anneau.fill(tuple(doses))
            afficher(doses)
        sleep_ms(30)
finally:
    anneau.clear()
