"""Communication : module Jacdac RGB Ring.

Allume l'anneau en rouge, en vert puis en bleu, une seconde chacun, puis en jaune pixel par
pixel, et l'éteint.

Matériel : le module RGB Ring du kit Jacdac A de KittenBot, branché sur le connecteur Jacdac de
la carte. L'anneau démarre à environ 10 % de luminosité. Sans le module, le programme ne s'arrête
pas : il affiche une ligne J01 et l'anneau ne fait rien.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import RgbRing

anneau = RgbRing()
print('Pixels :', anneau.num_pixels())

try:
    for couleur in ((255, 0, 0), (0, 255, 0), (0, 0, 255)):
        anneau.fill(couleur)
        sleep_ms(1000)
    for i in range(anneau.num_pixels()):  # un pixel après l'autre
        anneau.set_pixel(i, (255, 255, 0))
        anneau.show()
        sleep_ms(100)
finally:
    anneau.clear()
