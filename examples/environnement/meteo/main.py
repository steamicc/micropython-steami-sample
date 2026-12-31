"""Environnement : météo.

Affiche le composant de chaque mesure, puis chaque seconde la température (°C), l'humidité
relative (%), la pression (hPa) et l'altitude (m, pression standard au niveau de la mer de
1013,25 hPa). Boucle sans fin : Ctrl-C pour arrêter.

Matériel : les capteurs de la carte, aucun montage. V1c : le BME280 (`0x76`) fait les trois mesures
et le programme affiche trois fois `Composant : BME280`. V1a et V1b : le WSEN-HIDS (`0x5F`) pour la
température et l'humidité, le WSEN-PADS (`0x5D`) pour la pression. Si un capteur ne répond pas, ses
lectures valent `nan`.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Humidity, Pressure, Temperature

temperature = Temperature()
humidite = Humidity()
pression = Pressure()

for fonction in (temperature, humidite, pression):
    if fonction.begin():
        print('Composant :', fonction.chip())
    else:
        print('Pas de mesure :', fonction.error())

while True:
    print(
        '{:.1f} °C  {:.0f} %  {:.1f} hPa  {:.0f} m'.format(
            temperature.read(), humidite.read(), pression.read(), pression.altitude()
        )
    )
    sleep(1)
