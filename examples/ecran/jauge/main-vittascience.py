"""Écran : la jauge, version en blocs.

Affiche chaque seconde l'humidité arrondie sur une jauge en anneau de 0 à 100 %, avec le titre
« Humidité ». Contrairement à `main.py`, la jauge garde la couleur par défaut et n'écrit pas la
valeur. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : écran et capteur d'humidité de la carte (WSEN-HIDS sur une V1a ou une V1b, BME280 sur
une V1c). Aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin garde la même place sur les deux écrans.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Humidity, Screen

ecran = Screen()
ecran.begin()
humidite = Humidity()

while True:
    ecran.clear()
    ecran.title('Humidité')
    ecran.gauge(round(humidite.read()), 0, 100)
    ecran.show()
    sleep(1)
