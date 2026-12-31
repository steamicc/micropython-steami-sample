"""Avancé : mémoire libre.

Mesure le tas avec `gc` et `micropython.mem_info()` : le tas disponible et la mémoire libre au
départ, puis après `Screen().begin()` (qui réserve l'image de l'écran, le plus gros objet d'un
programme courant), puis après la création de `Temperature`. Affiche aussi la puce de l'écran, sa
taille et son état, la température lue, puis le résumé de `mem_info()`. Le programme se termine
ensuite.

Matériel : l'écran et le capteur de température de la carte, aucun montage. Le même programme
tourne sur V1a, V1b et V1c : l'image de l'écran fait 8 192 octets sur le SSD1327 de la V1a et de la
V1b, 28 800 octets (plus une bande de conversion de 7 680 octets) sur le GC9A01 de la V1c.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

import gc

import micropython
from steami import Screen

gc.collect()
print('Tas pour les objets :', gc.mem_free() + gc.mem_alloc(), 'octets')
print('Libre au départ :', gc.mem_free(), 'octets')

screen = Screen()
screen.begin()  # réserve l'image de l'écran avant le reste du programme
gc.collect()
print('Écran :', screen.chip(), screen.width, 'x', screen.height)
print('État :', screen.error() or 'OK')
print("Libre après l'écran :", gc.mem_free(), 'octets')

from steami import Temperature  # noqa: E402

temperature = Temperature()
print('Température :', temperature.read(), '°C')
gc.collect()
print('Libre après Temperature :', gc.mem_free(), 'octets')

micropython.mem_info()
