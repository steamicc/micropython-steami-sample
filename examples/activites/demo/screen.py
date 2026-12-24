"""Sous-menu ÉCRAN : quatre démos graphiques, TEXTE (les caractères ASCII en couleurs), GRIS
(bandes de gris), ANIM (cube 3D qui tourne) et STEAMI (un visage dont le regard bouge) ; MENU
quitte une démo.

Comme le croquis Arduino : chaque démo surveille un nouvel appui sur MENU (`was_pressed`),
au lieu d'attendre en boucle active sans anti-rebond, et STEAMI ne rate plus MENU entre deux
images. Tout s'adapte à l'écran : 128 px sur V1a/V1b, rond 240 px sur V1c.
"""

import math
from time import sleep_ms, ticks_diff, ticks_ms

from pins import afficher_menu, attendre_bouton, boucler, boutons, ecran
from steami_screen import BLACK, BLUE, DARK, GRAY, GREEN, LIGHT, RED, WHITE, YELLOW

ECRANS = ['TEXTE', 'GRIS', 'ANIM', 'STEAMI', 'QUITTER']


def menu_appuye():
    return boutons.was_pressed('MENU')


def attendre_sortie():
    while not menu_appuye():
        sleep_ms(10)


def afficher_texte():
    # Un glyphe fait 8 px de large, ecran.text_height() px de haut (8x8 sur 128 px, Spleen
    # 8x16 sur 240 px). 12 colonnes x 8 lignes sur 128 px ; 16 colonnes x 6 lignes sur 240 px,
    # avec 4 px entre les colonnes et 2 px entre les lignes. Le bloc reste dans l'écran rond.
    k = ecran.k
    marge = 2 * (k - 1)
    cell_l = 8 + 2 * marge
    cell_h = ecran.text_height() + marge
    colonnes = 12 if k == 1 else 16
    lignes = (96 + colonnes - 1) // colonnes
    x0 = (ecran.width - colonnes * cell_l) // 2 + marge
    y0 = (ecran.height - lignes * cell_h) // 2
    couleurs = (WHITE, LIGHT, GRAY, DARK, GREEN, RED, BLUE, YELLOW)
    ecran.clear()
    for i in range(32, 128):
        j = i - 32
        x = x0 + (j % colonnes) * cell_l
        y = y0 + (j // colonnes) * cell_h
        ecran.text(chr(i), (x, y), couleurs[i % len(couleurs)])
    ecran.show()
    attendre_sortie()


def afficher_gris():
    gris = (BLACK, DARK, GRAY, LIGHT, WHITE)
    ecran.clear()
    for r, couleur in enumerate(gris):
        y = r * ecran.height // len(gris)
        h = (r + 1) * ecran.height // len(gris) - y
        ecran.rect(0, y, ecran.width, h, couleur, fill=True)
    ecran.show()
    attendre_sortie()


def afficher_cube():
    pi = math.pi

    taille = ecran.u(700)
    largeur = ecran.width
    hauteur = ecran.height

    d = 3
    px = [-d, d, d, -d, -d, d, d, -d]
    py = [-d, -d, d, d, -d, -d, d, d]
    pz = [-d, -d, -d, -d, d, d, d, d]

    p2x = [0] * 8
    p2y = [0] * 8
    r = [0, 0, 0]

    while not menu_appuye():
        for a in range(3):
            r[a] += pi / 180.0  # un degré par image sur chaque axe
            if r[a] >= 2 * pi:
                r[a] = 0

        for i in range(8):
            px2 = px[i]
            py2 = math.cos(r[0]) * py[i] - math.sin(r[0]) * pz[i]
            pz2 = math.sin(r[0]) * py[i] + math.cos(r[0]) * pz[i]

            px3 = math.cos(r[1]) * px2 + math.sin(r[1]) * pz2
            py3 = py2
            pz3 = -math.sin(r[1]) * px2 + math.cos(r[1]) * pz2

            ax = math.cos(r[2]) * px3 - math.sin(r[2]) * py3
            ay = math.sin(r[2]) * px3 + math.cos(r[2]) * py3
            az = pz3 - 150

            p2x[i] = int(largeur / 2 + ax * taille / az)
            p2y[i] = int(hauteur / 2 + ay * taille / az)

        ecran.clear()

        for i in range(3):
            ecran.line(p2x[i], p2y[i], p2x[i + 1], p2y[i + 1], WHITE)
            ecran.line(p2x[i + 4], p2y[i + 4], p2x[i + 5], p2y[i + 5], WHITE)
            ecran.line(p2x[i], p2y[i], p2x[i + 4], p2y[i + 4], WHITE)

        ecran.line(p2x[3], p2y[3], p2x[0], p2y[0], WHITE)
        ecran.line(p2x[7], p2y[7], p2x[4], p2y[4], WHITE)
        ecran.line(p2x[3], p2y[3], p2x[7], p2y[7], WHITE)
        ecran.show()


# Les deux images du visage, 12 x 12 cases : le regard d'un côté, puis de l'autre.
VISAGE = (
    (
        '000000000000',
        '000000000000',
        '000000000000',
        '011100001110',
        '111110011111',
        '110110011011',
        '000000000000',
        '000000000000',
        '000000000000',
        '000000000000',
        '000000000000',
        '000000000000',
    ),
    (
        '000000000000',
        '000000000000',
        '000000000000',
        '011100001110',
        '111110011111',
        '111010011101',
        '000000000000',
        '000000000000',
        '000000000000',
        '000000000000',
        '000000000000',
        '000000000000',
    ),
)


def afficher_visage():
    ecran.clear()
    # Cases de 9 px sur l'écran de 128 px, la grille centrée sur l'écran.
    case = ecran.u(9)
    decalage = (ecran.width - 12 * case) // 2
    s = 0
    derniere = ticks_ms()
    premiere = True
    while not menu_appuye():
        if premiere or ticks_diff(ticks_ms(), derniere) >= 1000:  # une image par seconde
            premiere = False
            derniere = ticks_ms()
            s = (s + 1) % 2
            for y in range(12):
                for x in range(12):
                    couleur = WHITE if VISAGE[s][y][x] == '1' else BLACK
                    ecran.rect(
                        x * case + decalage, y * case + decalage, case, case, couleur, fill=True
                    )
            ecran.show()
        sleep_ms(10)


def montrer_ecran(index):
    if index == 0:
        afficher_texte()
    elif index == 1:
        afficher_gris()
    elif index == 2:
        afficher_cube()
    elif index == 3:
        afficher_visage()


async def menu_ecran():
    print('--- ÉCRAN ---')
    index = 0
    while True:
        afficher_menu('ÉCRAN', ECRANS, index)
        bouton = await attendre_bouton()
        if bouton == 'A':
            print('A')
            index -= 1
        elif bouton == 'B':
            print('B')
            index += 1
        elif bouton == 'MENU':
            if ECRANS[index] == 'QUITTER':
                break
            montrer_ecran(index)

        index = boucler(index, len(ECRANS))
