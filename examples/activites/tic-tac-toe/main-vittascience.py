"""Activité « Puissance 4 dans un cercle », version en blocs Vittascience.

Même jeu que `main.py` : deux joueurs, Croix (rouge) contre Rond (jaune), sur un plateau de 7
colonnes et 6 lignes limité au disque de l'écran. Le premier qui aligne 4 jetons (ligne,
colonne ou diagonale) gagne. Les colonnes et les lignes sont numérotées autour du plateau, et
un curseur indique la colonne courante.

Boutons :
  A     déplace le curseur d'une colonne vers la droite
  B     déplace le curseur d'une colonne vers la gauche
  MENU  lâche le jeton ; démarre la partie et la relance après la fin.
Les joueurs jouent à tour de rôle, la Croix commence.

Mêmes règles que `main.py` : MENU sur une colonne pleine ne pose rien et laisse la main au
même joueur ; un plateau plein sans vainqueur finit la partie sur « Égalité ! » ; un appui compte
une fois, même si le bouton reste enfoncé.

Il diffère de `main.py`, car les blocs ne lisent ni n'écrivent un élément de liste à un
indice calculé :
  - le plateau est une seule liste de 42 jetons, la case (x, y) à la place `y * 7 + x`, au
    lieu d'une liste de 6 lignes ;
  - `case(x, y)` lit un jeton en parcourant la liste, et `poser(x, y, joueur)` recopie la
    liste en changeant ce seul jeton ;
  - le plateau plein se lit case par case sur la ligne du haut, au lieu de `in`.
Et pour le dessin :
  - les positions sont en unités de 128 px, converties en pixels par `u()` : sur l'écran
    rond de 240 px, le plateau est décalé de 2 pixels vers le haut et vers la gauche et les
    cases font 22 ou 23 pixels au lieu de 22 ;
  - un trait de la croix est un triangle aplati (deux sommets confondus), car le bloc
    « ligne » rafraîchit l'écran à chaque trait ; le trait est doublé une demi-unité plus à
    droite, ce qui donne 1 pixel d'épaisseur sur 128 px et 2 sur 240 px ;
  - le curseur est un rectangle d'une case de large, sans découpe au bord du cercle (il est
    tout entier dans le cercle) ;
  - l'image d'une partie est effacée par un rectangle noir plein au lieu de `clear()` : après
    le bloc « effacer l'écran » suivi d'un appel de fonction, l'éditeur ajouterait un
    `show()` qui ferait clignoter l'écran ;
  - l'attente de MENU est écrite dans l'écran d'accueil et dans l'écran de fin, sans
    fonction `attendre_menu()` ;
  - les sous-titres sont en gris foncé (couleur par défaut du bloc « sous-titre ») au lieu
    de gris clair.

Matériel : écran de la carte (SSD1327 128x128 sur V1a et V1b, GC9A01 rond 240x240 sur V1c)
et boutons A, B et MENU. Aucun capteur.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite, puis appuyer sur MENU. Ctrl-C arrête le
programme, Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami import Buttons
from steami_screen import RED
from steami_screen import YELLOW
from steami_screen import BLACK
from steami_screen import WHITE
import math
import utime

ecran = Screen()
ecran.begin()
boutons = Buttons()


def ecran_menu():
    """Écran d'accueil : attend un appui sur MENU (un appui fait avant ne compte pas)."""
    ecran.clear()
    ecran.text('Puissance 4', at='CENTER')
    ecran.subtitle('MENU : jouer')
    ecran.show()
    while boutons.wait_for_press() != 'MENU':
        pass


def case(x, y):
    """Le jeton de la case (x, y) : 0 (vide), CROIX ou ROND."""
    place = y * COLONNES + x
    n = 0
    for jeton in plateau:
        if n == place:
            return jeton
        n = n + 1
    return 0


def poser(x, y, joueur):
    """Pose le jeton du joueur dans la case (x, y) : la liste est recopiée, sauf cette case."""
    global plateau
    place = y * COLONNES + x
    nouveau = []
    n = 0
    for jeton in plateau:
        if n == place:
            nouveau.append(joueur)
        else:
            nouveau.append(jeton)
        n = n + 1
    plateau = nouveau


def dans_cercle(px, py):
    dx = px - CENTRE
    dy = py - CENTRE
    return dx * dx + dy * dy <= RAYON * RAYON


def trait(x0, y0, x1, y1):
    """Un trait rouge, de (x0, y0) à (x1, y1) : un triangle aplati, deux sommets confondus."""
    ecran.triangle(
        ecran.u(x0),
        ecran.u(y0),
        ecran.u(x1),
        ecran.u(y1),
        ecran.u(x1),
        ecran.u(y1),
        color=RED,
        fill=False,
    )


def dessiner_case(x, y, joueur):
    px = DECALAGE_X + x * CASE
    py = DECALAGE_Y + y * CASE
    if dans_cercle(px + CASE / 2, py + CASE / 2):
        if joueur == CROIX:
            # deux diagonales, doublées une demi-unité plus à droite
            for d in [0, 0.5]:
                trait(px + d, py, px + (FIN + d), py + FIN)
                trait(px + d, py + FIN, px + (FIN + d), py)
        elif joueur == ROND:
            # anneau : disque plein, puis son intérieur effacé
            ecran.circle(
                ecran.u(px + CASE / 2),
                ecran.u(py + CASE / 2),
                ecran.u(5),
                color=YELLOW,
                fill=True,
            )
            ecran.circle(
                ecran.u(px + CASE / 2),
                ecran.u(py + CASE / 2),
                ecran.u(4),
                color=BLACK,
                fill=True,
            )


def dessiner_curseur(col):
    # un trait au-dessus du plateau, un en dessous ; 1,1 unité de haut : 1 pixel sur 128 px,
    # 2 sur 240 px
    px = DECALAGE_X + col * CASE
    ecran.rect(
        ecran.u(px),
        ecran.u(DECALAGE_Y - 2),
        ecran.u(CASE),
        ecran.u(1.1),
        color=WHITE,
        fill=True,
    )
    ecran.rect(
        ecran.u(px),
        ecran.u(BAS_PLATEAU + 1),
        ecran.u(CASE),
        ecran.u(1.1),
        color=WHITE,
        fill=True,
    )


def dessiner_numeros():
    # Chiffres de 8 pixels de large et ecran.text_height() de haut (8x8 sur 128 px, Spleen
    # 8x16 sur 240 px), centrés sur leur case, en pixels réels
    haut_chiffre = ecran.text_height()
    # Colonnes (numéros en haut, au-dessus du trait du curseur)
    py = ecran.u(DECALAGE_Y - 3) - haut_chiffre
    for col in range(0, COLONNES, 1):
        px = ecran.u(MILIEU_X + col * CASE) - 4
        ecran.text(str(col + 1), at=(px, py), color=WHITE)
    # Lignes (numéros à gauche du plateau)
    px = ecran.u(DECALAGE_X - 2) - 8
    for ligne in range(0, LIGNES, 1):
        py = ecran.u(MILIEU_Y + ligne * CASE) - math.floor(haut_chiffre / 2)
        ecran.text(str(ligne + 1), at=(px, py), color=WHITE)


def aligne(x, y, dx, dy, joueur):
    """Vrai si les 4 cases depuis (x, y) dans la direction (dx, dy) sont au joueur."""
    for i in range(0, 4, 1):
        if case(x + i * dx, y + i * dy) != joueur:
            return False
    return True


def vainqueur():
    for y in range(0, LIGNES, 1):
        for x in range(0, COLONNES, 1):
            joueur = case(x, y)
            if joueur != 0:
                # Horizontal
                if x + 3 < COLONNES:
                    if aligne(x, y, 1, 0, joueur):
                        return joueur
                # Vertical
                if y + 3 < LIGNES:
                    if aligne(x, y, 0, 1, joueur):
                        return joueur
                # Diagonale vers le bas à droite
                if x + 3 < COLONNES and y + 3 < LIGNES:
                    if aligne(x, y, 1, 1, joueur):
                        return joueur
                # Diagonale vers le haut à droite
                if x + 3 < COLONNES and y - 3 >= 0:
                    if aligne(x, y, 1, -1, joueur):
                        return joueur
    return 0


def plateau_plein():
    """Vrai si la ligne du haut est pleine : plus aucun jeton ne peut entrer."""
    for x in range(0, COLONNES, 1):
        if case(x, 0) == 0:
            return False
    return True


def partie():
    """Une partie : rend le vainqueur, ou NUL pour un match nul."""
    global plateau
    plateau = [0] * (COLONNES * LIGNES)
    joueur_courant = CROIX
    col_curseur = 0
    gagnant = 0
    while gagnant == 0:
        ecran.rect(ecran.u(0), ecran.u(0), ecran.u(128), ecran.u(128), color=BLACK, fill=True)
        # Plateau et numéros
        dessiner_numeros()
        place = 0
        for jeton in plateau:
            dessiner_case(place % COLONNES, math.floor(place / COLONNES), jeton)
            place = place + 1
        dessiner_curseur(col_curseur)
        ecran.show()
        utime.sleep_ms(50)
        # Lecture des boutons
        if boutons.was_pressed('A'):
            col_curseur = (col_curseur + 1) % COLONNES
        if boutons.was_pressed('B'):
            col_curseur = (col_curseur - 1) % COLONNES
        if boutons.was_pressed('MENU'):
            # Pose le jeton dans la case libre la plus basse de la colonne
            for y in range(LIGNES - 1, -1, -1):
                if case(col_curseur, y) == 0:
                    poser(col_curseur, y, joueur_courant)
                    gagnant = vainqueur()
                    if gagnant == 0 and plateau_plein():
                        gagnant = NUL
                    joueur_courant = ROND if joueur_courant == CROIX else CROIX
                    break
    return gagnant


def ecran_fin(gagnant):
    """Écran de fin : attend un appui sur MENU pour relancer."""
    ecran.clear()
    if gagnant == CROIX:
        ecran.text('Croix gagne !', at='CENTER')
    elif gagnant == ROND:
        ecran.text('Rond gagne !', at='CENTER')
    else:
        ecran.text('Égalité !', at='CENTER')
    ecran.subtitle('MENU pour', 'rejouer')
    ecran.show()
    while boutons.wait_for_press() != 'MENU':
        pass


# Constantes (en unités de 128 px)
COLONNES = 7
LIGNES = 6
CASE = 12
DECALAGE_X = 22  # bord gauche du plateau : (128 - 7 x 12) / 2
DECALAGE_Y = 28  # bord haut du plateau : (128 - 6 x 12) / 2
BAS_PLATEAU = 100  # bord bas du plateau : 28 + 6 x 12
MILIEU_X = 28  # milieu de la première colonne
MILIEU_Y = 34  # milieu de la première ligne
FIN = 11  # côté de la croix
CENTRE = 64
RAYON = 64
CROIX = 1
ROND = 2
NUL = 3  # match nul : plateau plein, pas de vainqueur
plateau = []
ecran_menu()
while True:
    ecran_fin(partie())
