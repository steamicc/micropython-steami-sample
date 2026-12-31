"""Écran : la jauge.

Affiche deux fois par seconde l'humidité mesurée sur une jauge en anneau bleue de 0 à 100 %,
avec le titre « Humidité » et la valeur par-dessus. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : écran et capteur d'humidité de la carte (WSEN-HIDS sur une V1a ou une V1b, BME280 sur
une V1c). Aucun montage. Quand la mesure manque, la jauge est vide et la valeur s'écrit `--`.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Humidity, Screen
from steami_screen import BLUE

screen = Screen()
screen.begin()  # en premier : l'image demande un grand bloc de mémoire
humidite = Humidity()
humidite.begin()

while True:
    h = humidite.read()  # nan quand la mesure manque
    screen.clear()
    screen.gauge(h, min_val=0, max_val=100, color=BLUE)  # d'abord la jauge : le texte passe dessus
    screen.title('Humidité')
    screen.value(round(h, 1), unit='%')  # une décimale, comme Arduino ; nan s'écrit --
    screen.show()
    sleep_ms(500)
