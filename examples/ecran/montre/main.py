"""Écran : la montre.

Affiche une montre à aiguilles qui part de 14:30:00 et compte les secondes depuis le démarrage
du programme. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : écran de la carte, aucun montage. L'heure de départ est écrite dans le programme : la
carte ne lit pas son horloge interne.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

import time

from steami import Screen

DEPART = 14 * 3600 + 30 * 60  # 14:30:00, l'heure affichée au démarrage

screen = Screen()
screen.begin()
debut = time.ticks_ms()

while True:
    s = DEPART + time.ticks_diff(time.ticks_ms(), debut) // 1000
    screen.clear()
    screen.watch(s // 3600 % 24, s // 60 % 60, s % 60)
    screen.show()
    time.sleep_ms(500)
