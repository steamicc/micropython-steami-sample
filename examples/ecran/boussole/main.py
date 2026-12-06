"""Écran : la boussole.

Affiche dix fois par seconde une rose des vents dont l'aiguille montre le nord. Boucle sans fin
(Ctrl-C pour arrêter).

Matériel : écran et magnétomètre LIS2MDL de la carte. Aucun montage. Le cap n'est juste qu'avec
une carte tenue à plat et un magnétomètre calibré (la calibration enregistrée dans la carte est
appliquée d'elle-même). Quand le magnétomètre ne répond pas, la rose s'affiche sans aiguille.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . run main.py`.
"""

from time import sleep_ms

from steami import Compass, Screen

screen = Screen()
screen.begin()
boussole = Compass()

while True:
    cap = boussole.heading()  # nan quand le magnétomètre ne répond pas
    screen.clear()
    screen.compass(cap)
    screen.show()
    sleep_ms(100)
