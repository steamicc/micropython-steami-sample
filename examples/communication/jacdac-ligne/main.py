"""Communication : module Jacdac Line Sensor.

Affiche cinq fois par seconde ce que voient les trois points du capteur de ligne : `#` pour une
surface claire, `.` pour une surface sombre, puis la lumière revenue, en pourcentage. Faire rouler
la bille du module sur une ligne noire et épaisse, tracée sur une feuille blanche : le `.` suit la
ligne.

Matériel : le module Line Sensor du Climate Action Kit de Forward Education, branché sur le
connecteur Jacdac de la carte. Sans le module, le programme ne s'arrête pas : il affiche une ligne
J01 et les mesures valent `nan`.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.88.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import LineSensor

capteur = LineSensor()

while True:
    vues = ''.join('#' if capteur.is_bright(point) else '.' for point in (1, 2, 3))
    print(vues, ' {:3.0f} % {:3.0f} % {:3.0f} %'.format(*capteur.read()))
    sleep_ms(200)
