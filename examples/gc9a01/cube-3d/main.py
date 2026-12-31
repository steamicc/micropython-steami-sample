"""Écran : un cube 3D qui tourne.

Un cube en fil de fer tourne sans fin au centre de l'écran, en perspective. Le programme détecte
l'écran de la carte et garde, pour chaque écran, son propre dessin :
  - V1c, écran rond couleur de 240 px (GC9A01) : le cube tourne sur deux axes, et ses arêtes sont
    de trois couleurs : rouge pour la face avant au départ, cyan pour la face arrière, jaune pour
    les quatre arêtes qui les relient ;
  - V1a et V1b, écran de 128 px à 16 niveaux de gris (SSD1327) : le cube tourne d'un degré par
    image sur ses trois axes, en arêtes blanches.
Ctrl-C arrête le programme et efface l'écran. Il n'écrit rien sur la console série.

Matériel : l'écran de la carte, sur toutes les révisions. Aucun montage.

L'écran est créé au début du programme : l'image demande un grand bloc de mémoire.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

import math

from steami import Screen
from steami_screen import BLACK, RED, WHITE, YELLOW

ecran = Screen()
ecran.begin()  # réserve l'image en mémoire, au début du programme

# Sur une V1c, l'écran fait 240 px ; sur une V1a ou une V1b, 128 px.
ECRAN_ROND = ecran.width == 240

# Les douze arêtes du cube, entre les huit sommets (numérotés de 0 à 7).
ARETES = (
    (0, 1),
    (1, 2),
    (2, 3),
    (3, 0),
    (4, 5),
    (5, 6),
    (6, 7),
    (7, 4),
    (0, 4),
    (1, 5),
    (2, 6),
    (3, 7),
)

# --- Écran rond de 240 px (V1c) ---

CYAN = (0, 255, 255)

CUBE = (
    (-1, -1, -1),
    (1, -1, -1),
    (1, 1, -1),
    (-1, 1, -1),
    (-1, -1, 1),
    (1, -1, 1),
    (1, 1, 1),
    (-1, 1, 1),
)

# face avant au départ, face arrière, puis les quatre arêtes qui les relient
COULEURS_ARETES = (RED, CYAN, YELLOW)

ecran_x = [0] * 8
ecran_y = [0] * 8
angle = 0.0


def dessiner_cube_rond():
    global angle
    ecran.clear(BLACK)

    sin_a = math.sin(angle)
    cos_a = math.cos(angle)
    sin_b = math.sin(angle * 0.7)
    cos_b = math.cos(angle * 0.7)

    for i, (x, y, z) in enumerate(CUBE):
        x1 = x * cos_a - z * sin_a
        z1 = x * sin_a + z * cos_a
        y1 = y * cos_b - z1 * sin_b
        z2 = y * sin_b + z1 * cos_b + 4.0

        ecran_x[i] = 120 + int(x1 * 110.0 / z2)
        ecran_y[i] = 120 + int(y1 * 110.0 / z2)

    for i, (a, b) in enumerate(ARETES):
        ecran.line(ecran_x[a], ecran_y[a], ecran_x[b], ecran_y[b], COULEURS_ARETES[i // 4])

    ecran.show()
    angle += 0.08


# --- Écran de 128 px à 16 niveaux de gris (V1a et V1b) ---

PI = math.pi
TAILLE = 700

D = 3
PX = [-D, D, D, -D, -D, D, D, -D]
PY = [-D, -D, D, D, -D, -D, D, D]
PZ = [-D, -D, -D, -D, D, D, D, D]

p2x = [0] * 8
p2y = [0] * 8
r = [0, 0, 0]


def dessiner_cube_gris():
    # Un degré de plus sur chaque axe, à chaque image.
    for a in range(3):
        r[a] += PI / 180.0
        if r[a] >= 360.0 * PI / 180.0:
            r[a] = 0

    for i in range(8):
        px2 = PX[i]
        py2 = math.cos(r[0]) * PY[i] - math.sin(r[0]) * PZ[i]
        pz2 = math.sin(r[0]) * PY[i] + math.cos(r[0]) * PZ[i]

        px3 = math.cos(r[1]) * px2 + math.sin(r[1]) * pz2
        py3 = py2
        pz3 = -math.sin(r[1]) * px2 + math.cos(r[1]) * pz2

        ax = math.cos(r[2]) * px3 - math.sin(r[2]) * py3
        ay = math.sin(r[2]) * px3 + math.cos(r[2]) * py3
        az = pz3 - 150

        p2x[i] = ecran.width / 2 + ax * TAILLE / az
        p2y[i] = ecran.height / 2 + ay * TAILLE / az

    ecran.clear(BLACK)
    for a, b in ARETES:
        ecran.line(int(p2x[a]), int(p2y[a]), int(p2x[b]), int(p2y[b]), WHITE)
    ecran.show()


try:
    while True:
        if ECRAN_ROND:
            dessiner_cube_rond()
        else:
            dessiner_cube_gris()
except KeyboardInterrupt:
    pass
finally:
    ecran.clear()
    ecran.show()
