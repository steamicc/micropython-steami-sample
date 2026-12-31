"""Communication : module Jacdac Relay.

Ferme le contact du relais une seconde sur deux, dix fois, et affiche l'état lu dans le module. Le
relais fait un clic à chaque changement. Le contact est ouvert à la fin, et avec Ctrl-C.

Matériel : les modules Relay et Power du kit Jacdac B de KittenBot, branchés sur le connecteur
Jacdac de la carte. Le module demande plus de courant que le connecteur de la carte n'en donne :
brancher aussi le module Power du kit, avec son chargeur. Sans lui, le programme affiche une ligne
J05. Le contact du relais accepte 5 V et 1 A au plus : ne jamais y brancher le secteur.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import Relay

relais = Relay()

try:
    for _ in range(10):
        relais.on()
        print('Contact fermé :', relais.is_on())
        sleep_ms(1000)
        relais.off()
        print('Contact fermé :', relais.is_on())
        sleep_ms(1000)
finally:
    relais.off()
