"""Communication : module Jacdac Rotary Button.

Affiche la position du bouton rotatif, en crans (20 par tour, croissante dans le sens des
aiguilles d'une montre), et le nombre d'appuis depuis la lecture précédente, deux fois par
seconde. Ctrl-C arrête le programme.

Matériel : le module Rotary Button du kit Jacdac A de KittenBot, branché sur le connecteur Jacdac
de la carte. Sans le module, le programme ne s'arrête pas : il affiche une ligne J01 et les mesures valent
`nan`.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import RotaryButton

molette = RotaryButton()

while True:
    print('Position :', molette.position(), 'crans, appuis :', molette.get_presses())
    sleep_ms(500)
