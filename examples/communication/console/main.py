"""Communication : la console et le graphe (programme en blocs Vittascience).

Écrit « Bonjour ! » dans la console au démarrage, puis envoie chaque seconde la température au
graphe du site Vittascience sous la forme `@Graph:Température:<valeur>|`, sans fin.

Matériel : le capteur de température de la carte, sur toutes les révisions. Aucun montage.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Temperature
import utime

steami_temperature = Temperature()

print('Bonjour !')

while True:
    print('@Graph:Température:' + str(steami_temperature.read()) + '|')
    utime.sleep_ms(50)
    utime.sleep(1)
