"""Communication : module Jacdac Accelerometer.

Affiche deux fois par seconde les forces mesurées sur les trois axes, en g, et le nom de chaque
geste fait avec le module, même pendant la pause : secousse, inclinaison, retournement, chute
libre.

Tenir le module avec son texte lisible. À plat, composants vers le haut, z vaut environ -1 ; le
bord gauche vers le bas, x vaut environ -1 ; le bord bas vers le bas, y vaut environ 1.

Matériel : le module Accelerometer du kit Jacdac B de KittenBot, branché sur le connecteur Jacdac
de la carte. Sans le module, le programme ne s'arrête pas : il affiche une ligne J01 et les mesures
valent `nan`.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from jacdac import Accelerometer

GESTES = {
    'shake': 'secousse',
    'freefall': 'chute libre',
    'tilt_up': 'bord bas vers le bas',
    'tilt_down': 'bord haut vers le bas',
    'tilt_left': 'bord gauche vers le bas',
    'tilt_right': 'bord droit vers le bas',
    'face_up': 'composants vers le haut',
    'face_down': 'composants vers le bas',
}

capteur = Accelerometer()

while True:
    x, y, z = capteur.read()
    print('x = {:.2f}  y = {:.2f}  z = {:.2f} g'.format(x, y, z))
    for geste, nom in GESTES.items():
        if capteur.was_gesture(geste):
            print('Geste :', nom)
    sleep_ms(500)
