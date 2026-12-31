"""Carte : forcer la révision.

Dit à la bibliothèque que la carte est une V1c, au lieu de la laisser la reconnaître, puis affiche
la révision et les composants dans la console. Utile quand la zone de configuration d'une carte est
vide ou fausse. `Steami.begin()` s'appelle avant toute autre classe de `steami`.

Matériel : aucun montage. Écrire 'V1a' ou 'V1b' pour une autre révision.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Steami

Steami.begin('V1c')  # force la V1c
Steami.print_info()  # affiche la révision et les composants
