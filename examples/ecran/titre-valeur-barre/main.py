"""Écran : titre, valeur et barre.

Affiche cinq fois par seconde la distance mesurée par le capteur de distance : le titre
« Distance » en haut, la valeur en millimètres au centre et une barre en bas, pleine à 500 mm.
Boucle sans fin (Ctrl-C pour arrêter).

Matériel : écran et capteur de distance VL53L1X de la carte, aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Distance, Screen

ecran = Screen()
ecran.begin()
distance = Distance()

while True:
    ecran.clear()
    ecran.title('Distance')
    ecran.value(distance.read(), unit='mm')
    ecran.bar(distance.read(), 500)
    ecran.show()
    sleep_ms(200)
