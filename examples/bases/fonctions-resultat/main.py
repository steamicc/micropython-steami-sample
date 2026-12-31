"""Bases de Python : une fonction qui donne un résultat.

Convertit la température en degrés Fahrenheit. `return` renvoie le résultat à la ligne qui a
appelé la fonction : on peut le ranger dans une variable, l'afficher ou calculer avec.

Pour aller plus loin : écrire `en_kelvin(celsius)`, qui ajoute 273,15.

Matériel : le capteur de température et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Screen, Temperature


def en_fahrenheit(celsius):
    return celsius * 1.8 + 32


ecran = Screen()
ecran.begin()
capteur = Temperature()
capteur.begin()

while True:
    celsius = capteur.read()
    fahrenheit = en_fahrenheit(celsius)
    print(round(celsius, 1), '°C =', round(fahrenheit, 1), '°F')
    ecran.clear()
    ecran.title('Fahrenheit')
    ecran.value(round(fahrenheit, 1), unit='F')
    ecran.subtitle(str(round(celsius, 1)) + ' C')
    ecran.show()
    sleep(1)
