"""Communication : curseur et anneau Jacdac.

Le module Slider règle le bleu du module RGB Ring : en bas l'anneau est éteint, en haut il est
bleu vif. Débrancher le curseur éteint l'anneau. Ctrl-C arrête le programme.

Matériel : les modules Slider et RGB Ring du kit Jacdac A de KittenBot, branchés sur le
connecteur Jacdac de la carte.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import RgbRing, Slider

anneau = RgbRing()
curseur = Slider()

try:
    while True:
        if curseur.is_connected():
            anneau.fill((0, 0, curseur.position() * 255 / 100))
        else:
            anneau.clear()
        sleep_ms(50)
finally:
    anneau.clear()
