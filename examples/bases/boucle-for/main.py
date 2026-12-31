"""Bases de Python : la boucle for.

Un compte à rebours de 5 à 1, puis un bip. `range(5, 0, -1)` donne 5, 4, 3, 2, 1 : le nombre de
départ, l'arrêt (jamais atteint) et le pas.

Pour aller plus loin : compter de 10 à 0, ou faire un bip court à chaque nombre.

Matériel : l'écran et le buzzer de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Screen, tone

ecran = Screen()
ecran.begin()

for nombre in range(5, 0, -1):
    print(nombre)
    ecran.clear()
    ecran.title('Départ dans')
    ecran.value(nombre)
    ecran.show()
    sleep(1)

ecran.clear()
ecran.text('Partez !')
ecran.show()
print('Partez !')
tone(880, 500)
sleep(1)
