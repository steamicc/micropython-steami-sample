"""Écran : le menu.

Affiche le titre « Menu » et une liste de quatre éléments (Température, Humidité, Pression,
Boussole ; « Temp. » sur l'écran de 128 px, où une ligne tient 10 caractères). Les boutons UP et DOWN du D-PAD déplacent la sélection ; elle fait le tour de la
liste (au-dessus du premier, elle revient au dernier). Boucle sans fin (Ctrl-C pour arrêter).

Matériel : écran et D-PAD de la carte, aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Screen

screen = Screen()
screen.begin()
boutons = Buttons()
boutons.begin()

# Une ligne de menu tient le repère et 10 caractères sur l'écran de 128 px : libellé court
PETIT_ECRAN = screen.width < 240
elements = ['Temp.' if PETIT_ECRAN else 'Température', 'Humidité', 'Pression', 'Boussole']
choix = 0

while True:
    if boutons.was_pressed('UP'):
        choix = (choix - 1) % len(elements)  # au-dessus du premier : le dernier
    if boutons.was_pressed('DOWN'):
        choix = (choix + 1) % len(elements)  # l'indice reste dans la liste
    screen.clear()
    screen.title('Menu')
    screen.menu(elements, selected=choix)
    screen.show()
    sleep_ms(20)
