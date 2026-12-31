"""Communication : modules du bus Jacdac.

Affiche toutes les deux secondes les modules branchés sur le connecteur Jacdac, avec leur
identifiant et leur nom. Brancher et débrancher des modules pendant que le programme tourne.
Ctrl-C arrête le programme.

Matériel : un ou plusieurs modules Jacdac de KittenBot, branchés sur le connecteur Jacdac de la
carte.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

import jacdac

while True:
    print('Modules du bus Jacdac :')
    if not jacdac.devices():  # affiche une ligne par module
        print('(aucun)')
    sleep_ms(2000)
