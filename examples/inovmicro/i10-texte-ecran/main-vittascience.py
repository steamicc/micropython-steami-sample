"""Fiche I-Novmicro : afficher du texte sur l'écran, version en blocs Vittascience.

D'après la fiche Afficher du texte sur l'écran du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : dessine une seule image en
mémoire puis l'affiche d'un coup avec `show()`, sans boucle.

Matériel : l'écran de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Screen

steami_screen = Screen()
steami_screen.begin()

steami_screen.clear()
steami_screen.title('Hello World')
steami_screen.text('<3', at='CENTER')
steami_screen.text('------------', at='S')
steami_screen.show()
