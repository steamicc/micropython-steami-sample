"""Petit projet : trouver pi au hasard.

Lance des points au hasard dans un carré. Certains tombent dans le disque dessiné à l'intérieur, les
autres dans les coins. La part de points dans le disque est égale au rapport des surfaces, pi / 4 :
la multiplier par 4 donne donc une valeur de pi.

Le résultat s'approche lentement de 3,1416 : pour une décimale de plus, il faut environ cent fois
plus de points. Calculer ainsi, avec le hasard, s'appelle la méthode de Monte-Carlo.

Pour aller plus loin : comparer le résultat de plusieurs cartes, puis faire la moyenne de la classe.

Matériel : l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import random

from steami import Screen
from steami_screen import BLUE, GRAY, YELLOW

PAR_IMAGE = 40

ecran = Screen()
ecran.begin()
cx, cy = ecran.center
demi = 55 * ecran.radius // 100  # demi-côté du carré, et rayon du disque

ecran.clear()
ecran.rect(cx - demi, cy - demi, 2 * demi, 2 * demi, GRAY)
ecran.circle(cx, cy, demi, GRAY)

points = 0
dedans = 0
while points < 20000:
    for _ in range(PAR_IMAGE):
        x = 2 * random() - 1  # entre -1 et 1
        y = 2 * random() - 1
        points += 1
        if x * x + y * y <= 1:
            dedans += 1
            couleur = YELLOW
        else:
            couleur = BLUE
        ecran.pixel(int(cx + x * demi), int(cy + y * demi), couleur)

    valeur = 4 * dedans / points
    # Effacer seulement les deux textes : le dessin reste
    ecran.rect(0, 0, ecran.width, cy - demi, (0, 0, 0), fill=True)
    ecran.rect(0, cy + demi, ecran.width, ecran.height, (0, 0, 0), fill=True)
    ecran.title('pi = {:.4f}'.format(valeur))
    ecran.subtitle(str(points) + ' points')
    ecran.show()
    if points % 1000 == 0:
        print('pi:', round(valeur, 4))
