"""Bases de Python : calculer avec une liste, version en blocs.

Écrit comme les blocs le régénèrent. Prend dix mesures de température, une toutes les 200 ms, puis
donne la plus petite, la plus grande et la moyenne. Sans la liste triée de `main.py`.

Matériel : le capteur de température de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Temperature
import utime

steami_temperature = Temperature()

mesures = []
for count in range(10):
    mesures.append(round(steami_temperature.read(), 1))
    utime.sleep_ms(200)
print('Mesures : ' + str(mesures))
print('Minimum : ' + str(min(mesures)))
print('Maximum : ' + str(max(mesures)))
print('Moyenne : ' + str(round(sum(mesures) / len(mesures), 2)))
