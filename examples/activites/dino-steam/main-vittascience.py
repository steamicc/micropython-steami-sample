"""Activité « Dino Steam », version en blocs Vittascience : une course sans fin.

Même jeu que `main.py` : le personnage STeaMi saute par-dessus des cactus qui arrivent de plus
en plus vite. Chaque cactus passé donne un point ; le score s'affiche en bas. Au démarrage,
un écran d'accueil attend MENU.

Boutons :
  A     petit saut
  B     grand saut
  MENU  démarre la partie, la met en pause (« Pause » s'affiche, un nouvel appui la
        reprend) et la relance après le game over.

Mêmes règles que `main.py` : mêmes sauts, même gravité, même accélération, même collision
(seuil y > 70) ; un appui bref sur A ou B entre deux images n'est pas perdu.

Il diffère de `main.py` :
  - les deux personnages (STeaMi et le cactus) ne sont pas des images en octets lues bit à
    bit : chaque suite de pixels allumés d'une ligne est un rectangle plein, écrit dans le
    programme (15 rectangles pour STeaMi, 5 pour le cactus) ; le dessin est le même, pixel
    pour pixel ;
  - le bloc « rectangle » compte en unités de 128 px : `pave()` lui donne des pixels réels
    en les multipliant d'abord par `ECHELLE` (128 / largeur de l'écran), avec une marge d'un
    demi-pixel pour que `u()`, qui tronque, retombe sur le même pixel ;
  - la largeur de l'écran en pixels est lue par `u(128)`, car l'éditeur remplace
    `ecran.width` par 128 ; `PIX`, le côté d'un pixel de personnage, est
    `round(largeur / 128)` au lieu de `ecran.k` (1 sur 128 px, 2 sur 240 px dans les deux
    cas) ;
  - une partie s'arrête par une variable `perdu` au lieu de `return` au milieu de la
    boucle ;
  - les valeurs de départ 120.0, 1.0 et 0.0 et la vitesse maximale 6.0 sont écrites en
    entiers, comme le bloc « nombre » les écrit (les calculs donnent les mêmes valeurs) ;
  - le test de collision passe par une variable `touche` (les deux conditions sur x) ;
  - l'image d'une partie est effacée par un rectangle noir plein au lieu de `clear()` : après
    le bloc « effacer l'écran » suivi d'un appel de fonction, l'éditeur ajouterait un
    `show()` qui ferait clignoter l'écran ;
  - l'attente de MENU est écrite dans l'écran d'accueil, la pause et l'écran de fin, sans
    fonction `attendre_menu()`.

Matériel : écran de la carte (SSD1327 128x128 sur V1a et V1b, GC9A01 rond 240x240 sur V1c)
et boutons A, B et MENU. Aucun capteur.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite, puis appuyer sur MENU. Ctrl-C arrête le
programme, Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami import Buttons
from steami_screen import WHITE
from steami_screen import GREEN
from steami_screen import BLACK
import utime

ecran = Screen()
ecran.begin()
boutons = Buttons()


def ecran_menu():
    """Écran d'accueil : attend un appui sur MENU (un appui fait avant ne compte pas)."""
    ecran.clear()
    ecran.text('Dino Steam', at='CENTER')
    ecran.subtitle('MENU : jouer', 'A/B : sauter')
    ecran.show()
    while boutons.wait_for_press() != 'MENU':
        pass


def pave(x, y, largeur, hauteur, couleur):
    """Rectangle plein en pixels réels."""
    # u() tronque vers 0 : une demi-unité vers l'extérieur garde le bon pixel, même à gauche
    # de l'écran (cactus qui sort)
    marge = 0.5 if x >= 0 else -0.5
    ecran.rect(
        ecran.u((x + marge) * ECHELLE),
        ecran.u((y + 0.5) * ECHELLE),
        ecran.u((largeur + 0.5) * ECHELLE),
        ecran.u((hauteur + 0.5) * ECHELLE),
        color=couleur,
        fill=True,
    )


def dessiner_steami(x, y):
    # x, y en unités de 128 px ; le bas du sprite garde sa hauteur au-dessus du sol
    px = ecran.u(x)
    py = SOL_PX - (ecran.u(BAS_STEAMI - y) + 11 * PIX)
    # une ligne du sprite par rectangle, ou plusieurs suites de pixels sur une ligne
    pave(px + 2 * PIX, py, 4 * PIX, PIX, WHITE)
    pave(px + PIX, py + PIX, 6 * PIX, PIX, WHITE)
    pave(px, py + 2 * PIX, 8 * PIX, PIX, WHITE)
    pave(px, py + 3 * PIX, 2 * PIX, PIX, WHITE)
    pave(px + 3 * PIX, py + 3 * PIX, 3 * PIX, PIX, WHITE)
    pave(px + 7 * PIX, py + 3 * PIX, PIX, PIX, WHITE)
    pave(px, py + 4 * PIX, PIX, PIX, WHITE)
    pave(px + 2 * PIX, py + 4 * PIX, PIX, PIX, WHITE)
    pave(px + 4 * PIX, py + 4 * PIX, PIX, PIX, WHITE)
    pave(px + 6 * PIX, py + 4 * PIX, PIX, PIX, WHITE)
    pave(px, py + 5 * PIX, 8 * PIX, 2 * PIX, WHITE)
    pave(px + PIX, py + 7 * PIX, 6 * PIX, PIX, WHITE)
    pave(px + 2 * PIX, py + 8 * PIX, 4 * PIX, PIX, WHITE)
    pave(px + PIX, py + 9 * PIX, 6 * PIX, PIX, WHITE)
    pave(px, py + 10 * PIX, 8 * PIX, PIX, WHITE)


def dessiner_cactus(x):
    # x en unités de 128 px (décimal accepté : ecran.u() rend un entier)
    px = ecran.u(x)
    py = SOL_PX - 6 * PIX
    pave(px + 2 * PIX, py, PIX, 6 * PIX, GREEN)
    pave(px + 4 * PIX, py + PIX, PIX, 2 * PIX, GREEN)
    pave(px + 3 * PIX, py + 2 * PIX, PIX, PIX, GREEN)
    pave(px, py + 2 * PIX, PIX, 2 * PIX, GREEN)
    pave(px + PIX, py + 3 * PIX, PIX, PIX, GREEN)


def appui(nom):
    """Un bouton compte s'il est tenu, ou s'il a été appuyé depuis l'image d'avant."""
    vu = boutons.was_pressed(nom)
    return vu or boutons.is_pressed(nom)


def partie():
    """Une partie : rend le score quand le personnage touche un cactus."""
    pos_cactus = 120
    y_steami = SOL_Y
    vitesse_y = 0
    points = 0
    # Variables dynamiques
    vitesse_cactus = 1
    gravite = 0.5
    perdu = False
    while not perdu:
        # Fond : image effacée, puis le sol
        ecran.rect(ecran.u(0), ecran.u(0), ecran.u(128), ecran.u(128), color=BLACK, fill=True)
        pave(0, SOL_PX, LARGEUR_ECRAN, PIX, WHITE)
        # Déplacement du cactus
        pos_cactus = pos_cactus - vitesse_cactus
        if pos_cactus < POS_MIN:
            pos_cactus = 128
            points = points + 1
            # Accélération progressive
            vitesse_cactus = min(vitesse_cactus + VITESSE_INCREMENT, VITESSE_CACTUS_MAX)
            gravite = min(gravite + 0.02, GRAVITE_MAX)
        dessiner_cactus(pos_cactus)
        # Gestion du saut
        saut_a = appui('A')
        saut_b = appui('B')
        if saut_a and y_steami == SOL_Y:
            vitesse_y = SAUT_PETIT
        if saut_b and y_steami == SOL_Y:
            vitesse_y = SAUT_GRAND
        # Gravité
        y_steami = y_steami + vitesse_y
        vitesse_y = vitesse_y + gravite
        if y_steami > SOL_Y:
            y_steami = SOL_Y
            vitesse_y = 0
        dessiner_steami(STEAMI_X, int(y_steami))
        # Score
        ecran.text(str(points), at='S')
        # Collision (en entiers pour comparer correctement)
        cactus_x = int(pos_cactus)
        touche = STEAMI_X + 8 > cactus_x and STEAMI_X < cactus_x + 5
        if touche and y_steami > 70:
            perdu = True
        else:
            # Pause
            if boutons.was_pressed('MENU'):
                ecran.text('Pause', at='N')
                ecran.show()
                while boutons.wait_for_press() != 'MENU':
                    pass
            ecran.show()
            utime.sleep_ms(20)
    return points


def ecran_fin(points):
    """Écran de fin : attend un appui sur MENU pour relancer."""
    ecran.clear()
    ecran.text('PERDU !', at='N')
    ecran.text('Score : ' + str(points), at='CENTER')
    ecran.subtitle('MENU pour', 'rejouer')
    ecran.show()
    while boutons.wait_for_press() != 'MENU':
        pass


# Constantes (en unités de 128 px)
SOL_Y = 78
BAS_STEAMI = 79  # 90 moins les 11 lignes du personnage
STEAMI_X = 20
SAUT_PETIT = -5
SAUT_GRAND = -6
# Limites de la difficulté
VITESSE_CACTUS_MAX = 6
VITESSE_INCREMENT = 0.15
GRAVITE_MAX = 1.5
POS_MIN = -10
# Mise à l'échelle : un pixel de personnage fait PIX pixels réels, le sol est à SOL_PX.
# LARGEUR_ECRAN est la largeur de l'écran en pixels réels (128 ou 240).
LARGEUR_ECRAN = ecran.u(128)
ECHELLE = 128 / LARGEUR_ECRAN
PIX = round(LARGEUR_ECRAN / 128)
SOL_PX = ecran.u(90)
ecran_menu()
while True:
    ecran_fin(partie())
