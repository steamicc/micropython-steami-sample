"""Écran : la jauge.

Affiche dix fois par seconde la distance mesurée sur une jauge en anneau de 0 à 1000 mm, avec
la valeur et le titre par-dessus. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : écran et capteur de distance VL53L1X de la carte. Aucun montage. Quand aucune cible
n'est vue, la valeur s'écrit `--`.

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

while True:
    mm = distance.read()  # -1 quand aucune cible n'est vue
    screen.clear()
    screen.gauge(mm, min_val=0, max_val=1000)  # d'abord la jauge...
    screen.value(mm if mm >= 0 else "--", unit="mm")  # ... puis le texte par-dessus
    screen.title("Distance")
    screen.show()
    sleep_ms(100)
