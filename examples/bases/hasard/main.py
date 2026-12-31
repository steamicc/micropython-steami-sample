"""Bases de Python : le hasard.

Que faire maintenant ? Un appui sur A tire une activité au sort dans la liste. `choice()` prend un
élément au hasard ; il peut sortir deux fois de suite.

Pour aller plus loin : écrire ses propres activités, ou ajouter une durée au hasard avec
`randint(5, 30)`.

Matériel : le bouton A et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import choice
from time import sleep_ms

from steami import Buttons, Screen

activites = ['Dessiner', 'Lire', 'Danser', 'Ranger', 'Coder', 'Dormir']

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

ecran.clear()
ecran.title('Que faire ?')
ecran.subtitle('Bouton A')
ecran.show()

while True:
    if boutons.was_pressed('A'):
        activite = choice(activites)
        print(activite)
        ecran.clear()
        ecran.title('Que faire ?')
        ecran.text(activite)
        ecran.subtitle('Bouton A')
        ecran.show()
    sleep_ms(50)
