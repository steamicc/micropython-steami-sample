"""Écran : les visages.

Affiche un visage en pixel art, au centre de l'écran. Le bouton A passe au visage suivant, le
bouton B au précédent, en faisant le tour de la galerie : les six visages intégrés (HAPPY, SAD,
SURPRISED, SLEEPING, ANGRY, LOVE, ce dernier en rouge), puis un dessin personnel (SOURIRE, 8
octets, un par ligne de haut en bas, le bit 0x80 à gauche). La console série (`mpremote`) écrit le
nom du visage à chaque changement. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : écran et boutons A et B de la carte, aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Screen
from steami_screen import RED

# Un dessin personnel : 8 octets, un par ligne de haut en bas, le bit 0x80 à gauche
SOURIRE = (0x00, 0x24, 0x24, 0x00, 0x00, 0x42, 0x3C, 0x00)

# Les six visages intégrés (noms de `steami_screen`), puis le dessin personnel
NOMS = ['HAPPY', 'SAD', 'SURPRISED', 'SLEEPING', 'ANGRY', 'LOVE', 'SOURIRE']
NOMBRE = len(NOMS)

screen = Screen()
screen.begin()
boutons = Buttons()
boutons.begin()
choix = 0
print('Bouton A : visage suivant, bouton B : visage précédent')

while True:
    avant = choix
    if boutons.was_pressed('A'):
        choix = (choix + 1) % NOMBRE
    if boutons.was_pressed('B'):
        choix = (choix + NOMBRE - 1) % NOMBRE
    if choix != avant:
        print(NOMS[choix])

    screen.clear()
    if choix == 5:
        screen.face('love', color=RED)  # un cœur rouge
    elif choix < 5:
        screen.face(NOMS[choix].lower())  # un des six visages intégrés
    else:
        screen.face(SOURIRE)  # le dessin personnel
    screen.show()
    sleep_ms(50)
