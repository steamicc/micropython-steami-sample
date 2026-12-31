"""Bases de Python : calculer avec une liste.

Prend dix mesures de température, une toutes les 200 ms, puis donne la plus petite, la plus
grande, la moyenne et la liste triée.

- `append()` ajoute une valeur à la fin de la liste ;
- `min()`, `max()`, `sum()` et `len()` lisent toute la liste ;
- `sorted()` donne une nouvelle liste, du plus petit au plus grand.

Souffler sur la carte pendant les mesures pour les voir changer.

Pour aller plus loin : calculer la médiane, la valeur du milieu de la liste triée.

Matériel : le capteur de température de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Temperature

capteur = Temperature()
capteur.begin()

mesures = []
for i in range(10):
    mesures.append(round(capteur.read(), 1))
    sleep_ms(200)

print('Mesures :', mesures)
print('Minimum :', min(mesures))
print('Maximum :', max(mesures))
print('Moyenne :', round(sum(mesures) / len(mesures), 2))
print('Triées :', sorted(mesures))
