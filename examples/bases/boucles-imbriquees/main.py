"""Bases de Python : une boucle dans une boucle.

Dessine un damier. La première boucle choisit la ligne ; pour chaque ligne, la deuxième parcourt
toutes les colonnes. Avec 8 lignes et 8 colonnes, le dessin se fait 64 fois.

Une case sur deux est colorée : celles dont la somme ligne + colonne est paire (`% 2` donne le
reste de la division par 2).

Pour aller plus loin : changer `CASES`, ou les couleurs.

Matériel : l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami_screen import BLUE, YELLOW

CASES = 8

ecran = Screen()
ecran.begin()
cote = ecran.width // CASES

ecran.clear()
for ligne in range(CASES):
    for colonne in range(CASES):
        if (ligne + colonne) % 2 == 0:
            couleur = YELLOW
        else:
            couleur = BLUE
        ecran.rect(colonne * cote, ligne * cote, cote, cote, couleur, fill=True)
ecran.show()
print(CASES * CASES, 'cases')
