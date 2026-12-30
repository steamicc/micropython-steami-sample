"""Écran : deux valeurs côte à côte, version en blocs.

Même programme que `main.py`, écrit avec les seuls blocs de l'éditeur Vittascience : la température
à gauche, l'humidité à droite, un trait entre les deux et le verdict de confort en bas. Le trait est
donné dans le repère de 128 pixels de la page Blocs du wiki, converti en pixels de l'écran par
`steami_screen.u()`, et chaque plage de confort a sa variable. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : écran et capteurs de température et d'humidité de la carte (WSEN-HIDS sur une V1a ou une
V1b, BME280 sur une V1c). Aucun montage. Sans mesure, la valeur s'écrit `--` et le verdict devient
« Sans mesure ».

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin garde la même place sur les deux écrans.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Screen
from steami import Temperature
from steami import Humidity
import math
import utime

steami_screen = Screen()
steami_screen.begin()
steami_temperature = Temperature()
steami_humidity = Humidity()

while True:
    t = steami_temperature.read()
    h = steami_humidity.read()
    steami_screen.clear()
    steami_screen.title('Confort')
    steami_screen.line(
        steami_screen.u(64),
        steami_screen.u(32),
        steami_screen.u(64),
        steami_screen.u(96),
        color=(102, 102, 102),
    )
    steami_screen.value(round(t, 1), unit='°C', at='W', label='TEMP')
    steami_screen.value(round(h, 1), unit='%', at='E', label='HUM')
    temperature_ok = t >= 19 and t <= 24
    humidite_ok = h >= 40 and h <= 60
    if math.isnan(t) or math.isnan(h):
        steami_screen.subtitle('Sans mesure')
    elif temperature_ok and humidite_ok:
        steami_screen.subtitle('Confortable', color=(119, 255, 119))
    else:
        steami_screen.subtitle('À améliorer', color=(255, 85, 85))
    steami_screen.show()
    utime.sleep(1)
