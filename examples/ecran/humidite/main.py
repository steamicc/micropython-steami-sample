"""Écran : l'humidité.

Affiche chaque seconde l'humidité : le titre en haut, la valeur au centre avec son unité, une
barre de 0 à 100 et le nom du capteur en bas. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : écran et capteur d'humidité de la carte (WSEN-HIDS sur une V1a ou une V1b, BME280 sur
une V1c). Aucun montage. Sans mesure, la valeur s'écrit `--` et la barre reste vide.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Humidity, Screen

screen = Screen()
screen.begin()  # en premier : l'image demande un grand bloc de mémoire
humidite = Humidity()
humidite.begin()

while True:
    h = humidite.read()  # nan si la mesure manque
    screen.clear()
    screen.title('Humidité')  # en haut
    screen.value(round(h, 1), unit='%')  # une décimale, comme Arduino ; nan s'écrit --
    screen.bar(h)  # barre remplie de 0 à 100, vide pour nan
    screen.subtitle(humidite.chip())  # nom du capteur, en bas
    screen.show()
    sleep(1)
