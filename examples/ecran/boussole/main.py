"""Écran : la boussole.

Affiche en continu une rose des vents dont l'aiguille montre le nord. Un appui sur MENU lance une
calibration de 12 secondes (tourner la carte dans tous les sens) : la console série (`mpremote`)
écrit « Calibration : tourner la carte dans tous les sens pendant 12 s » puis « Calibration
terminée », et l'écran ne change pas pendant ce temps. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : écran, magnétomètre LIS2MDL et bouton MENU de la carte. Aucun montage. Le cap n'est
juste qu'avec une carte tenue à plat et un magnétomètre calibré. Quand le magnétomètre ne
répond pas, la rose s'affiche sans aiguille.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from steami import Buttons, Compass, Screen

screen = Screen()
screen.begin()  # d'abord l'écran : son image demande un grand bloc de mémoire
boussole = Compass()
boussole.begin()
boutons = Buttons()
boutons.begin()

while True:
    # une tape brève sur MENU faite pendant le dessin est retrouvée à la lecture suivante
    if boutons.was_pressed('MENU'):
        print('Calibration : tourner la carte dans tous les sens pendant 12 s')
        boussole.calibrate()  # 12 s par défaut ; calibrate(secondes) pour une autre durée
        print('Calibration terminée')

    cap = boussole.heading()  # nan quand le magnétomètre ne répond pas
    screen.clear()
    screen.compass(cap)  # l'aiguille montre le nord ; nan : rose sans aiguille
    screen.show()
