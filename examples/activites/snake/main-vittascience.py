"""Activité « Snake dans un cercle », version en blocs Vittascience.

Même jeu que `main.py` : le serpent avance sur une grille de 32 x 32 cases, limitée au disque
de l'écran. Il mange les pommes rouges et grandit ; il perd s'il touche son corps ou le bord
du cercle. Le score s'affiche en bas, en gris foncé.

Boutons :
  A     tourne à droite (quart de tour dans le sens des aiguilles d'une montre)
  B     tourne à gauche
  MENU  démarre la partie et la relance après le game over.

Mêmes règles que `main.py` : un appui sur A ou B tourne une seule fois ; le serpent peut
entrer dans la case que sa queue quitte au même moment ; la pomme n'apparaît jamais sous le
serpent ; si le serpent remplit tout le cercle, la partie s'arrête.

Il diffère de `main.py` :
  - une case est un seul nombre, `y * 32 + x`, et le serpent une liste de ces nombres, de la
    queue (premier élément) à la tête (dernier élément), au lieu d'une liste de couples
    (x, y) de la tête à la queue : la tête est ajoutée à la fin et la queue retirée au
    début ; la pomme est aussi un numéro de case ;
  - « la case est-elle dans le serpent ? » est une fonction qui parcourt la liste, au lieu
    de `in` ;
  - la direction donne le pas (dx, dy) par une suite de `if` au lieu d'un tableau ;
  - une partie s'arrête par une variable `fin` au lieu de `return` au milieu de la boucle ;
  - l'image d'une partie est effacée par un rectangle noir plein au lieu de `clear()` : après
    le bloc « effacer l'écran » suivi d'un appel de fonction, l'éditeur ajouterait un
    `show()` qui ferait clignoter l'écran ;
  - l'attente de MENU est écrite dans l'écran d'accueil et dans l'écran de fin, sans
    fonction `attendre_menu()` ;
  - les cases sont placées en unités de 128 px par `u()` (7 ou 8 pixels sur l'écran rond de
    240 px, grille sur toute la largeur) au lieu d'une grille de 7 pixels centrée ; une case
    est dessinée sur 4,5 unités (8 pixels sur 240 px, 4 sur 128 px) pour que les cases
    voisines se touchent ;
  - les sous-titres sont en gris foncé (couleur par défaut du bloc « sous-titre ») au lieu
    de gris clair.

Matériel : écran de la carte (SSD1327 128x128 sur V1a et V1b, GC9A01 rond 240x240 sur V1c)
et boutons A, B et MENU. Aucun capteur.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite, puis appuyer sur MENU. Ctrl-C arrête le
programme, Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami import Buttons
import math
import random
from steami_screen import BLACK
from steami_screen import DARK
from steami_screen import WHITE
from steami_screen import RED
import utime

ecran = Screen()
ecran.begin()
boutons = Buttons()


def ecran_menu():
    """Écran d'accueil : attend un appui sur MENU (un appui fait avant ne compte pas)."""
    ecran.clear()
    ecran.text('SERPENT ROND', at='CENTER')
    ecran.subtitle('MENU : jouer', 'A/B : tourner')
    ecran.show()
    while boutons.wait_for_press() != 'MENU':
        pass


def dans_cercle(x, y):
    """Vrai si la case (x, y) est dans le cercle."""
    dx = x * TAILLE_CASE - CENTRE_CASE
    dy = y * TAILLE_CASE - CENTRE_CASE
    return dx * dx + dy * dy <= RAYON * RAYON


def dessiner_case(case, couleur):
    """Dessine une case (numéro y * 32 + x) si elle est dans le cercle."""
    x = case % LARGEUR_GRILLE
    y = math.floor(case / LARGEUR_GRILLE)
    if dans_cercle(x, y):
        ecran.rect(
            ecran.u(x * TAILLE_CASE),
            ecran.u(y * TAILLE_CASE),
            ecran.u(TAILLE_CASE + 0.5),
            ecran.u(TAILLE_CASE + 0.5),
            color=couleur,
            fill=True,
        )


def dans_serpent(case):
    """Vrai si la case est une case du serpent."""
    for morceau in serpent:
        if morceau == case:
            return True
    return False


def nouvelle_pomme():
    """Nouvelle pomme dans le cercle, hors du serpent."""
    global pomme
    while True:
        x = random.randint(0, LARGEUR_GRILLE - 1)
        y = random.randint(0, HAUTEUR_GRILLE - 1)
        pomme = y * LARGEUR_GRILLE + x
        if dans_cercle(x, y) and not dans_serpent(pomme):
            break


def partie():
    """Une partie : rend le score à la fin."""
    global serpent
    serpent = [16 * LARGEUR_GRILLE + 16]  # case du centre (16, 16)
    direction = 0
    nouvelle_pomme()
    score = 0
    fin = False
    while not fin:
        # Lecture des boutons : un appui, un quart de tour
        if boutons.was_pressed('A'):
            direction = (direction + 1) % 4
        elif boutons.was_pressed('B'):
            direction = (direction + 3) % 4
        # Pas du serpent : droite, bas, gauche, haut
        if direction == 0:
            dx = 1
            dy = 0
        elif direction == 1:
            dx = 0
            dy = 1
        elif direction == 2:
            dx = -1
            dy = 0
        else:
            dx = 0
            dy = -1
        x = serpent[-1] % LARGEUR_GRILLE + dx
        y = math.floor(serpent[-1] / LARGEUR_GRILLE) + dy
        tete = y * LARGEUR_GRILLE + x
        mange = tete == pomme
        # Collision avec soi-même ou sortie du cercle ? Si le serpent ne mange pas, sa
        # queue libère sa case à ce tour : elle ne compte pas.
        if not dans_cercle(x, y):
            fin = True
        elif dans_serpent(tete) and (mange or tete != serpent[0]):
            fin = True
        else:
            # Ajout de la nouvelle tête ; sans pomme, la queue s'en va
            serpent.append(tete)
            if mange:
                score = score + 1
                if len(serpent) >= cases_cercle:
                    fin = True
                else:
                    nouvelle_pomme()
            else:
                serpent.pop(0)
        if not fin:
            # Score en bas, tracé en premier : le serpent et la pomme passent par-dessus
            ecran.rect(ecran.u(0), ecran.u(0), ecran.u(128), ecran.u(128), color=BLACK, fill=True)
            ecran.text(str(score), at='S', color=DARK)
            for morceau in serpent:
                dessiner_case(morceau, WHITE)
            dessiner_case(pomme, RED)
            ecran.show()
            utime.sleep_ms(VITESSE_MS)
    return score


def ecran_fin(score):
    """Écran de fin : attend un appui sur MENU pour relancer."""
    ecran.clear()
    ecran.text('PERDU !', at='N')
    ecran.text('Score : ' + str(score), at='CENTER')
    ecran.subtitle('MENU pour', 'rejouer')
    ecran.show()
    while boutons.wait_for_press() != 'MENU':
        pass


# Constantes (en unités de 128 px)
TAILLE_CASE = 4
CENTRE_CASE = 62  # centre du cercle (64) moins une demi-case
RAYON = 64
LARGEUR_GRILLE = 32
HAUTEUR_GRILLE = 32
VITESSE_MS = 150
serpent = []
pomme = 0
# Nombre de cases dans le cercle
cases_cercle = 0
for y in range(0, HAUTEUR_GRILLE, 1):
    for x in range(0, LARGEUR_GRILLE, 1):
        if dans_cercle(x, y):
            cases_cercle = cases_cercle + 1
ecran_menu()
while True:
    ecran_fin(partie())
