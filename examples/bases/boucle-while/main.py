"""Bases de Python : la boucle while.

Attend qu'une main s'approche à moins de 20 cm, puis salue. La boucle `while` recommence **tant
que** sa condition est vraie : on ne sait pas d'avance combien de tours elle fera.

`read()` donne la distance en millimètres, ou -1 quand rien n'est devant le capteur : il faut
continuer à attendre dans ce cas aussi.

Pour aller plus loin : changer la distance, ou recommencer après le salut avec `while True:`.

Matériel : le capteur de distance et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Distance, Screen

ecran = Screen()
ecran.begin()
capteur = Distance()
capteur.begin()

ecran.clear()
ecran.text('Approche...')
ecran.show()

distance = capteur.read()
while distance < 0 or distance > 200:
    sleep_ms(100)
    distance = capteur.read()

print('Une main à', distance, 'mm')
ecran.clear()
ecran.face('happy', compact=False)
ecran.show()
