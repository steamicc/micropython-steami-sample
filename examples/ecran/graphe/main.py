"""Écran : le graphe.

Trace la courbe des 30 dernières pressions mesurées (de 950 à 1050 hPa), une mesure par seconde,
avec le titre « Pression » en haut et le nom du capteur en bas. Boucle sans fin (Ctrl-C pour
arrêter).

Matériel : écran et capteur de pression de la carte (WSEN-PADS sur une V1a ou une V1b, BME280 sur
une V1c). Aucun montage. Une mesure qui manque (`nan`) laisse un trou dans la courbe.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Pressure, Screen

screen = Screen()
screen.begin()  # en premier : l'image demande un grand bloc de mémoire
pression = Pressure()
pression.begin()
mesures = []

while True:
    mesures.append(pression.read())  # nan quand la mesure manque : un trou dans la courbe
    if len(mesures) > 30:
        mesures.pop(0)  # garde les 30 dernières mesures
    screen.clear()
    screen.title('Pression')
    screen.graph(mesures, min_val=950, max_val=1050)  # dernière valeur, bornes, axes et courbe
    screen.subtitle(pression.chip())  # nom du capteur
    screen.show()
    sleep(1)  # une mesure par seconde
