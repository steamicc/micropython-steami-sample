"""Carte : le premier programme.

Affiche chaque seconde la température sur l'écran (titre « Bonjour », valeur en °C) et l'écrit
dans la console, sans fin.

Matériel : le capteur de température et l'écran de la carte, sur toutes les révisions. Aucun
montage.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Screen, Temperature

ecran = Screen()
ecran.begin()
capteur = Temperature()

while True:
    temperature = round(capteur.read(), 1)
    ecran.clear()
    ecran.title('Bonjour')
    ecran.value(temperature, unit='°C')
    ecran.show()
    print(temperature, '°C')
    sleep(1)
