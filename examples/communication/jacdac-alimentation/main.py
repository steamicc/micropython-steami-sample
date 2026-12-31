"""Communication : module Jacdac Power.

Affiche chaque seconde l'état du module d'alimentation, et prévient quand il a coupé le courant
parce que les modules en demandaient trop.

Matériel : le module Power du kit Jacdac B de KittenBot et son chargeur, branchés sur le connecteur
Jacdac de la carte. Sans le module, le programme ne s'arrête pas : il affiche une ligne J01 et
l'état « absent ».

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import PowerModule

ETATS = {
    'POWERING': 'alimente les modules',
    'OVERLOAD': 'surcharge',
    'OVERPROVISION': 'une autre source alimente déjà les modules',
    'DISALLOWED': 'coupé',
    '': 'absent',
}

alimentation = PowerModule()

while True:
    print('Module Power :', ETATS[alimentation.status()])
    if alimentation.was_overloaded():
        print('Surcharge : débrancher un servo ou une bande de LED')
    sleep_ms(1000)
