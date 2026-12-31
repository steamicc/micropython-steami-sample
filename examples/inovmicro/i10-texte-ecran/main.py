"""Fiche I-Novmicro : afficher du texte sur l'écran.

D'après la fiche Afficher du texte sur l'écran du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Compose une seule image en mémoire — un titre, un cœur en texte au centre et un trait en bas —
puis l'envoie à l'écran avec `show()`. Sans boucle : le dessin reste affiché jusqu'au programme
suivant.

Matériel : l'écran de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Screen

ecran = Screen()
ecran.begin()

# Tout est dessiné en mémoire tampon : rien n'apparaît à l'écran avant show().
ecran.clear()
ecran.title('Hello World')
ecran.text('<3', at='CENTER')
ecran.text('------------', at='S')
ecran.show()
