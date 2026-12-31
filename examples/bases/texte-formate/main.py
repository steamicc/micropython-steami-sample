"""Bases de Python : écrire une valeur dans un texte.

Place des mesures dans une phrase. Dans un texte précédé de `f`, ce qui est entre accolades est
remplacé par sa valeur ; `:.1f` garde une décimale, `:.0f` aucune.

Pour aller plus loin : ajouter la pression, avec `Pressure`, en hectopascals.

Matériel : les capteurs de température et d'humidité de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Humidity, Temperature

thermometre = Temperature()
hygrometre = Humidity()
thermometre.begin()
hygrometre.begin()

while True:
    temperature = thermometre.read()
    humidite = hygrometre.read()
    print(f"Il fait {temperature:.1f} °C, avec {humidite:.0f} % d'humidité.")
    sleep(2)
