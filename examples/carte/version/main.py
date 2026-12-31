"""Carte : la révision et la distance.

Affiche une seule fois, sur l'écran et sur la console série (`mpremote`), le nom de la révision
de la carte (V1a, V1b ou V1c), puis `distance : oui` ou `distance : non` selon que la carte a un
capteur de distance. Le programme s'arrête ensuite : l'écran garde l'affichage.

Matériel : l'écran de la carte (SSD1327 128x128 sur V1a et V1b, GC9A01 rond 240x240 sur V1c).
Aucun montage. `Steami.release_name()` reconnaît la révision et `Steami.has(Function.DISTANCE)`
dit si elle a le capteur VL53L1X.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Function, Screen, Steami

ecran = Screen()
ecran.begin()

ecran.clear()
print(Steami.release_name())
ecran.title(Steami.release_name())
if Steami.has(Function.DISTANCE):
    ecran.subtitle('distance : oui')
else:
    ecran.subtitle('distance : non')
ecran.show()
