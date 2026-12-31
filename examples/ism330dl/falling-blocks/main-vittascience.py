"""Accéléromètre : les blocs qui tombent, version en blocs.

Écrit comme les blocs le régénèrent. Incliner la carte déplace la pièce, B la tourne, A la lâche.
Une ligne pleine disparaît et rapporte un point. Sans les couleurs, les niveaux, l'ombre ni la
pièce suivante de `main.py`.

Matériel : l'accéléromètre, l'écran, le buzzer et les boutons A et B de la carte. Aucun montage,
toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import math
import random
from steami import Accelerometer
from steami import Buttons
from steami import Screen
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()
steami_accelerometer = Accelerometer()


def place_libre(forme, ligne, colonne):
    for carre in forme:
        rang = ligne - math.floor(carre / 4)
        case_x = colonne + carre % 4
        if rang < 0 or case_x < 0 or case_x > 9:
            return False
        rangee = grille[int(rang)]
        if rangee[int(case_x)] == 1:
            return False
    return True


def tourner(forme):
    nouvelle = []
    for carre in forme:
        nouvelle.append(4 * (carre % 4) + (cote - (1 + math.floor(carre / 4))))
    return nouvelle


def dessiner(forme, ligne, colonne):
    global trace
    for case in trace:
        steami_screen.rect(
            steami_screen.u(39 + 5 * (case % 10)),
            steami_screen.u(109 - 5 * math.floor(case / 10)),
            steami_screen.u(4),
            steami_screen.u(4),
            color=(0, 0, 0),
            fill=True,
        )
    trace = []
    for carre in forme:
        case = 10 * (ligne - math.floor(carre / 4)) + (colonne + carre % 4)
        trace.append(case)
        steami_screen.rect(
            steami_screen.u(39 + 5 * (case % 10)),
            steami_screen.u(109 - 5 * math.floor(case / 10)),
            steami_screen.u(4),
            steami_screen.u(4),
            color=(255, 255, 85),
            fill=True,
        )
    steami_screen.show()


def dessiner_grille():
    steami_screen.clear()
    steami_screen.rect(
        steami_screen.u(38),
        steami_screen.u(13),
        steami_screen.u(51),
        steami_screen.u(101),
        color=(153, 153, 153),
        fill=False,
    )
    steami_screen.text(str(score), at='E')
    for rang in range(0, 20, 1):
        rangee = grille[int(rang)]
        for case_x in range(0, 10, 1):
            if rangee[int(case_x)] == 1:
                steami_screen.rect(
                    steami_screen.u(39 + 5 * case_x),
                    steami_screen.u(109 - 5 * rang),
                    steami_screen.u(4),
                    steami_screen.u(4),
                    color=(119, 255, 119),
                    fill=True,
                )
    steami_screen.show()


def poser():
    global trace, score
    for case in trace:
        rangee = grille[int(math.floor(case / 10))]
        rangee[int(case % 10)] = 1
    trace = []
    pleines = 0
    for rang in range(19, -1, -1):
        if min(grille[int(rang)]) == 1:
            grille.pop(int(rang))
            grille.append([0] * 10)
            pleines = pleines + 1
    if pleines > 0:
        score = score + pleines
        tone(int(880), int(200))
        dessiner_grille()


formes = [
    [0, 1, 2, 3],
    [0, 1, 4, 5],
    [1, 4, 5, 6],
    [1, 2, 4, 5],
    [0, 1, 5, 6],
    [0, 4, 5, 6],
    [2, 4, 5, 6],
]
while True:
    grille = []
    for count in range(20):
        grille.append([0] * 10)
    trace = []
    score = 0
    dessiner_grille()
    perdu = False
    while not perdu:
        numero = random.randint(0, 6)
        forme = formes[int(numero)]
        cote = 3
        if numero == 0:
            cote = 4
        elif numero == 1:
            cote = 2
        ligne = 19
        colonne = 3
        perdu = not place_libre(forme, ligne, colonne)
        tombe = not perdu
        chute = utime.ticks_ms()
        while tombe:
            penche = steami_accelerometer.y()
            if penche > 0.35 and place_libre(forme, ligne, colonne + 1):
                colonne = colonne + 1
            if penche < -0.35 and place_libre(forme, ligne, colonne - 1):
                colonne = colonne - 1
            if steami_buttons.was_pressed('B') and place_libre(tourner(forme), ligne, colonne):
                forme = tourner(forme)
            if steami_buttons.was_pressed('A'):
                while place_libre(forme, ligne - 1, colonne):
                    ligne = ligne - 1
            dessiner(forme, ligne, colonne)
            if utime.ticks_diff(utime.ticks_ms(), chute) > 500:
                chute = utime.ticks_ms()
                if place_libre(forme, ligne - 1, colonne):
                    ligne = ligne - 1
                else:
                    poser()
                    tombe = False
            utime.sleep_ms(100)
    print('Lignes : ' + str(score))
    tone(int(150), int(600))
    steami_screen.clear()
    steami_screen.title('Perdu', color=(255, 85, 85))
    steami_screen.value(score, unit='lignes')
    steami_screen.subtitle('B : rejouer')
    steami_screen.show()
    while steami_buttons.wait_for_press() != 'B':
        pass
