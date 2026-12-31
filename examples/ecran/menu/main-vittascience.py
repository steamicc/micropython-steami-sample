"""Écran : le menu, version en blocs.

Efface l'écran, écrit le titre « Menu » et affiche la liste Mesurer, Afficher, Quitter avec le
deuxième élément choisi (le rang des blocs commence à 1, celui de `screen.menu()` à 0). Aucun
bouton n'intervient et le programme s'arrête après le dessin.

Matériel : écran de la carte, aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin garde la même place sur les deux écrans.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Screen

ecran = Screen()
ecran.begin()

ecran.clear()
ecran.title('Menu')
ecran.menu(['Mesurer', 'Afficher', 'Quitter'], selected=1)
ecran.show()
