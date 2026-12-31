"""Écran : les visages.

Affiche un visage au centre de l'écran. Le bouton A passe au visage suivant, le bouton B au
précédent, en faisant le tour de la galerie : les treize visages et les trois signes intégrés (un
cœur, dessiné en rouge, une coche et une croix), puis un dessin personnel (SOURIRE, 8 octets, un
par ligne de haut en bas, le bit 0x80 à gauche). La console série (`mpremote`) écrit le nom du
visage à chaque changement. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : écran et boutons A et B de la carte, aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.89.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Screen
from steami_screen import RED

# Un dessin personnel : 8 octets, un par ligne de haut en bas, le bit 0x80 à gauche
SOURIRE = (0x00, 0x24, 0x24, 0x00, 0x00, 0x42, 0x3C, 0x00)

# Les visages et les signes intégrés (noms de `steami_screen`), puis le dessin personnel
NOMS = [
    'HAPPY',
    'SAD',
    'SURPRISED',
    'SLEEPING',
    'ANGRY',
    'LOVE',
    'NEUTRAL',
    'WINK',
    'JOY',
    'SILLY',
    'CONFUSED',
    'COOL',
    'SKULL',
    'YES',
    'NO',
    'HEART',
    'SOURIRE',
]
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
    if NOMS[choix] == 'HEART':
        screen.face('heart', color=RED)  # un cœur rouge
    elif NOMS[choix] == 'SOURIRE':
        screen.face(SOURIRE)  # le dessin personnel
    else:
        screen.face(NOMS[choix].lower())  # un visage ou un signe intégré
    screen.show()
    sleep_ms(50)
