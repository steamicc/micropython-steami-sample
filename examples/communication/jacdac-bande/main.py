"""Communication : module Jacdac RGB Strip.

Fait courir un point bleu le long d'une bande de LED, trois fois, puis l'éteint. Mettre dans
`LONGUEUR` le nombre de LED de la bande, 32 au plus.

Matériel : les modules RGB Strip et Power du kit Jacdac B de KittenBot, branchés sur le connecteur
Jacdac de la carte, et une bande de LED sur le module RGB Strip. Le module demande plus de courant
que le connecteur de la carte n'en donne : brancher aussi le module Power du kit, avec son
chargeur. Sans lui, le programme affiche une ligne J05. La bande démarre à environ 10 % de
luminosité.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint la bande ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import RgbStrip

LONGUEUR = 10

bande = RgbStrip(length=LONGUEUR)

try:
    for _ in range(3):
        for i in range(LONGUEUR):
            bande.set_pixel(i, (0, 0, 255))
            bande.set_pixel((i - 1) % LONGUEUR, (0, 0, 0))  # la LED précédente s'éteint
            bande.show()
            sleep_ms(100)
finally:
    bande.clear()
