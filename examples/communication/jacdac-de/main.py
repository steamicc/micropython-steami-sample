"""Communication : dé à secouer Jacdac.

Secouer le module Accelerometer, au bout de son câble, lance le dé : des faces défilent, puis la
dernière reste. Le module Haptic Output vibre alors autant de fois que le dé a de points : on peut
lire le résultat les yeux fermés.

Pour aller plus loin : cacher l'écran, et deviner le tirage avec le vibreur seul.

Matériel : les modules Accelerometer et Haptic Output du kit Jacdac B de KittenBot, branchés sur le
connecteur Jacdac de la carte, et l'écran. Sans le vibreur, le dé marche quand même.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import randint
from time import sleep_ms

from steami import Screen
from steami_screen import BLACK, LIGHT, RED, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import Accelerometer, Haptic  # noqa: E402

# Les points de chaque face, en (colonne, ligne) sur une grille de 3 sur 3
POINTS = (
    ((1, 1),),
    ((0, 0), (2, 2)),
    ((0, 0), (1, 1), (2, 2)),
    ((0, 0), (2, 0), (0, 2), (2, 2)),
    ((0, 0), (2, 0), (1, 1), (0, 2), (2, 2)),
    ((0, 0), (2, 0), (0, 1), (2, 1), (0, 2), (2, 2)),
)

capteur = Accelerometer()
vibreur = Haptic()
cx, cy = ecran.center


def dessiner(valeur, message=''):
    cote = ecran.width // 3
    gauche, haut = cx - cote // 2, cy - cote // 2
    ecran.clear()
    ecran.rect(gauche, haut, cote, cote, WHITE, fill=True)
    for colonne, ligne in POINTS[valeur - 1]:
        px = gauche + (2 * colonne + 1) * cote // 6
        py = haut + (2 * ligne + 1) * cote // 6
        ecran.circle(px, py, cote // 12, RED if valeur == 1 else BLACK, fill=True)
    if message:
        ecran.subtitle(message, color=LIGHT)
    ecran.show()


def lancer():
    """Huit tirages de plus en plus lents ; seul le dernier compte."""
    for i in range(8):
        valeur = randint(1, 6)
        dessiner(valeur)
        sleep_ms(30 * i)
    return valeur


dessiner(1, 'Secouer le module')
try:
    while True:
        if capteur.was_gesture('shake'):
            tirage = lancer()
            print('Tirage :', tirage)
            for _ in range(tirage):
                vibreur.vibrate(150)
                sleep_ms(400)
            capteur.was_gesture('shake')  # oublier une secousse faite pendant le lancer
        sleep_ms(20)
finally:
    vibreur.vibrate(0)
