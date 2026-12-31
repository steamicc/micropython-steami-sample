"""Communication : module Jacdac Keycap Button.

Affiche chaque seconde le nombre d'appuis sur le bouton carré pendant la seconde écoulée. Les
appuis faits pendant la pause comptent : la bibliothèque écoute le bouton en arrière-plan. Ctrl-C
arrête le programme.

Matériel : le module Keycap Button du kit Jacdac A de KittenBot, branché sur le connecteur Jacdac
de la carte. Sans le module, le programme ne s'arrête pas : il affiche une ligne J01 et compte
0 appui.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import KeycapButton

bouton = KeycapButton()

while True:
    print('Appuis cette seconde :', bouton.get_presses())
    sleep_ms(1000)
