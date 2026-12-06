"""Écran : le graphe.

Trace la courbe des 30 dernières distances mesurées (de 0 à 1000 mm), une mesure toutes les
500 ms, avec la légende « Distance » en bas. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : écran et capteur de distance VL53L1X de la carte. Aucun montage. Une mesure sans cible
n'est pas ajoutée à la courbe.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . run main.py`.
"""

from time import sleep_ms

from steami import Distance, Screen

screen = Screen()
screen.begin()
distance = Distance()
mesures = []

while True:
    mm = distance.read()  # -1 quand aucune cible n'est vue
    if mm >= 0:
        mesures.append(mm)
        if len(mesures) > 30:
            mesures.pop(0)  # garde les 30 dernières mesures
    screen.clear()
    screen.graph(mesures, min_val=0, max_val=1000)
    screen.subtitle("Distance")
    screen.show()
    sleep_ms(500)
