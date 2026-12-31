"""Accéléromètre : le labyrinthe, version en blocs.

Écrit comme les blocs le régénèrent. La carte creuse un labyrinthe au hasard, puis l'incliner
déplace le carré jaune jusqu'au carré vert. Le chemin le plus court se calcule pendant le
creusement, sans l'algorithme de Dijkstra de `main.py`.

Matériel : l'accéléromètre, l'écran et le buzzer de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import math
import random
from steami import Accelerometer
from steami import Screen
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_accelerometer = Accelerometer()


def dessiner_case(case, couleur):
    steami_screen.rect(
        steami_screen.u(19 + 7 * (case % 13)),
        steami_screen.u(19 + 7 * math.floor(case / 13)),
        steami_screen.u(7.5),
        steami_screen.u(7.5),
        color=couleur,
        fill=True,
    )
    steami_screen.show()


def ouvrir(case):
    cases[int(case)] = 0
    dessiner_case(case, (0, 0, 0))


def remplir():
    global cases, distances
    distances = [0] * 169
    cases = [2] * 13
    for i in range(0, 11, 1):
        cases.append(2)
        for j in range(0, 11, 1):
            cases.append(1)
        cases.append(2)
    for k in range(0, 13, 1):
        cases.append(2)
    steami_screen.clear()
    steami_screen.rect(
        steami_screen.u(26),
        steami_screen.u(26),
        steami_screen.u(77),
        steami_screen.u(77),
        color=(153, 153, 153),
        fill=True,
    )
    steami_screen.show()


def creuser():
    pile = [28]
    ouvrir(28)
    while len(pile) > 0:
        case = pile[-1]
        choix = []
        for pas in [-26, 26, -2, 2]:
            if cases[int(case + pas)] == 1:
                choix.append(pas)
        if len(choix) == 0:
            pile.pop()
        else:
            pas = random.choice(choix)
            ouvrir(case + pas / 2)
            ouvrir(case + pas)
            distances[int(case + pas)] = distances[int(case)] + 2
            pile.append(case + pas)


def direction():
    ax = steami_accelerometer.x()
    ay = steami_accelerometer.y()
    if math.fabs(ax) < 0.3 and math.fabs(ay) < 0.3:
        return 0
    if math.fabs(ax) >= math.fabs(ay):
        if ax > 0:
            return -13
        return 13
    if ay > 0:
        return 1
    return -1


cases = []
distances = []
while True:
    remplir()
    creuser()
    joueur = 28
    pas = 0
    dessiner_case(140, (119, 255, 119))
    dessiner_case(joueur, (255, 255, 85))
    while joueur != 140:
        mouvement = direction()
        if mouvement != 0 and cases[int(joueur + mouvement)] == 0:
            dessiner_case(joueur, (0, 0, 0))
            joueur = joueur + mouvement
            dessiner_case(joueur, (255, 255, 85))
            pas = pas + 1
        utime.sleep_ms(200)
    print('Sorti en ' + str(pas) + ' pas, minimum ' + str(distances[140]))
    tone(int(880), int(400))
    steami_screen.clear()
    steami_screen.title('Sorti !', color=(119, 255, 119))
    steami_screen.value(pas, unit='pas')
    steami_screen.subtitle('Minimum : ' + str(distances[140]))
    steami_screen.show()
    utime.sleep(4)
