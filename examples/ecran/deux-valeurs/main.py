"""Écran : deux valeurs côte à côte.

Affiche chaque seconde la température à gauche et l'humidité à droite, séparées par un trait, et dit
en bas si la pièce est confortable : « Confortable » en vert de 19 à 24 °C avec 40 à 60 % d'humidité,
« À améliorer » en rouge sinon. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : écran et capteurs de température et d'humidité de la carte (WSEN-HIDS sur une V1a ou une
V1b, BME280 sur une V1c). Aucun montage. Sans mesure, la valeur s'écrit `--` et le verdict devient
« Sans mesure ».

La carte chauffe : elle indique environ 5 °C de plus que l'air de la pièce, et une humidité plus
basse. Le verdict porte sur les valeurs affichées ; le programme `projets/visage-confort` corrige cet
écart.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte : le trait se place
à partir du centre et du rayon de l'écran.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from math import isnan
from time import sleep

from steami import Humidity, Screen, Temperature
from steami_screen import DARK, GREEN, RED

screen = Screen()
screen.begin()  # en premier : l'image demande un grand bloc de mémoire
thermometre = Temperature()
thermometre.begin()
hygrometre = Humidity()
hygrometre.begin()

x, y = screen.center
demi = screen.radius // 2  # le trait occupe la moitié de la hauteur de l'écran

while True:
    t = thermometre.read()  # nan si la mesure manque
    h = hygrometre.read()
    screen.clear()
    screen.title('Confort')
    screen.line(x, y - demi, x, y + demi, DARK)
    screen.value(round(t, 1), unit='°C', at='W', label='TEMP')  # à gauche (ouest)
    screen.value(round(h, 1), unit='%', at='E', label='HUM')  # à droite (est)
    if isnan(t) or isnan(h):
        screen.subtitle('Sans mesure')
    elif 19 <= t <= 24 and 40 <= h <= 60:
        screen.subtitle('Confortable', color=GREEN)
    else:
        screen.subtitle('À améliorer', color=RED)
    screen.show()
    sleep(1)
