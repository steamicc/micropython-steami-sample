"""Écran : un œil qui cligne.

Un œil de 16 x 16 points, agrandi six fois (96 x 96 px sur 128 px), cligne sans fin au centre de
l'écran. Il passe par quatre états (ouvert, plissé, mi-clos, fermé), chacun affiché plus ou moins
longtemps : l'œil reste ouvert 1,2 s, puis le clignement dure environ 0,3 s. Chaque point allumé
du dessin devient un carré plein. Ctrl-C arrête le programme et efface l'écran. Il n'écrit rien
sur la console série.

Matériel : l'écran de la carte, sur toutes les révisions. Aucun montage. L'œil est dessiné en
blanc sur fond noir, la taille d'un point suit la taille de l'écran (`ecran.u()`).

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Screen
from steami_screen import WHITE

# === Écran ===
ecran = Screen()
ecran.begin()  # réserve l'image en mémoire, au début du programme

# === Dimensions du dessin et échelle ===
LARGEUR_OEIL = 16
HAUTEUR_OEIL = 16
ECHELLE = ecran.u(6)  # chaque point devient un carré de 6 x 6 px : 96 x 96 px sur 128 px

# === Dessins de l'œil (16 x 16 points, une ligne de 16 bits par rangée, le point de gauche en
# bit de poids fort) ===

OEIL_OUVERT = (
    0b0000000000000000,
    0b0011111110000000,
    0b0100000001000000,
    0b1001100110010000,
    0b1010010101010000,
    0b1000000110000000,
    0b0100000001000000,
    0b0011111110000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
)

OEIL_PLISSE = (
    0b0000000000000000,
    0b0011111110000000,
    0b0100000001000000,
    0b1001100110010000,
    0b1001100110010000,
    0b1000000110000000,
    0b0100000001000000,
    0b0011111110000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
)

OEIL_MI_CLOS = (
    0b0000000000000000,
    0b0011111110000000,
    0b0100000001000000,
    0b1000000110010000,
    0b1011110101010000,
    0b1000000110000000,
    0b0100000001000000,
    0b0011111110000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
)

OEIL_FERME = (
    0b0000000000000000,
    0b0011111110000000,
    0b0100000001000000,
    0b1000000000010000,
    0b1011111111010000,
    0b1000000000000000,
    0b0100000001000000,
    0b0011111110000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
    0b0000000000000000,
)

# === Animation : ouvert, plissé, mi-clos, fermé, mi-clos, plissé, ouvert ===
IMAGES = [
    OEIL_OUVERT,
    OEIL_PLISSE,
    OEIL_MI_CLOS,
    OEIL_FERME,
    OEIL_FERME,
    OEIL_MI_CLOS,
    OEIL_PLISSE,
    OEIL_OUVERT,
]

PAUSES = [1200, 60, 50, 40, 40, 50, 60, 400]  # ms par image


def dessiner_oeil(dessin):
    """Dessine l'œil agrandi, centré sur l'écran."""
    largeur = LARGEUR_OEIL * ECHELLE
    hauteur = HAUTEUR_OEIL * ECHELLE
    x0 = (ecran.width - largeur) // 2
    y0 = (ecran.height - hauteur) // 2

    ecran.clear()
    for y, rangee in enumerate(dessin):
        for x in range(LARGEUR_OEIL):
            if rangee >> (LARGEUR_OEIL - 1 - x) & 1:
                ecran.rect(x0 + x * ECHELLE, y0 + y * ECHELLE, ECHELLE, ECHELLE, WHITE, fill=True)
    ecran.show()


# === Boucle d'animation ===
try:
    while True:
        for image, pause in zip(IMAGES, PAUSES):
            dessiner_oeil(image)
            sleep_ms(pause)
except KeyboardInterrupt:
    pass
finally:
    ecran.clear()
    ecran.show()
