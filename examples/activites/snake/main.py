"""Activité « Snake dans un cercle ».

Le serpent avance sur une grille de 32 x 32 cases, limitée au disque de l'écran. Il mange
les pommes rouges et grandit ; il perd s'il touche son corps ou le bord du cercle. Le
score s'affiche en bas, en gris foncé.

Boutons :
  A     tourne à droite (quart de tour dans le sens des aiguilles d'une montre)
  B     tourne à gauche
  MENU  démarre la partie et la relance après le game over.

Matériel : écran de la carte (SSD1327 128x128 sur V1a et V1b, GC9A01 rond 240x240 sur V1c)
et boutons A, B et MENU. Aucun capteur.

Le jeu calcule sur une grille de 128 px (cases de 4) ; à l'écran, une case fait 4 pixels sur
128 px (V1a, V1b) et 7 pixels sur l'écran rond de 240 px (V1c), et la grille est centrée.

Comme le croquis Arduino de même nom : un appui sur A ou B tourne une seule fois, même si
le bouton reste enfoncé ; le serpent peut entrer dans la case que sa queue quitte au même
moment ; la première pomme n'apparaît jamais sous la tête ; si le serpent remplit tout le
cercle, la partie s'arrête.

Lancer : `mpremote soft-reset mount . repl`, puis `import main` à l'invite, puis appuyer sur MENU.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import random
from time import sleep_ms

from steami import Buttons, Screen
from steami_screen import DARK, LIGHT, RED, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

# Constantes (en unités de 128 px)
TAILLE_CASE = 4
CENTRE_X = 64
CENTRE_Y = 64
RAYON = 64
LARGEUR_GRILLE = 128 // TAILLE_CASE
HAUTEUR_GRILLE = 128 // TAILLE_CASE
VITESSE_MS = 150  # durée d'une image : vitesse du jeu

# Une case fait CASE pixels réels ; la grille est centrée
CASE = ecran.width // LARGEUR_GRILLE
ORIGINE_X = (ecran.width - LARGEUR_GRILLE * CASE) // 2
ORIGINE_Y = (ecran.height - HAUTEUR_GRILLE * CASE) // 2

# Directions dans le sens des aiguilles d'une montre : A passe à la suivante (tourne à
# droite), B à la précédente (tourne à gauche).
DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))  # droite, bas, gauche, haut


def dans_cercle(x, y):
    """Vrai si la case est dans le cercle."""
    dx = x * TAILLE_CASE + TAILLE_CASE // 2 - CENTRE_X
    dy = y * TAILLE_CASE + TAILLE_CASE // 2 - CENTRE_Y
    return dx * dx + dy * dy <= RAYON * RAYON


def dessiner_case(x, y, couleur):
    """Dessine une case si elle est dans le cercle."""
    if dans_cercle(x, y):
        ecran.rect(ORIGINE_X + x * CASE, ORIGINE_Y + y * CASE, CASE, CASE, couleur, fill=True)


# Nombre de cases dans le cercle
CASES_CERCLE = sum(
    1 for y in range(HAUTEUR_GRILLE) for x in range(LARGEUR_GRILLE) if dans_cercle(x, y)
)


def attendre_menu():
    """Attend un appui sur MENU (un appui fait avant ne compte pas)."""
    while boutons.wait_for_press() != 'MENU':
        pass


def ecran_menu():
    ecran.clear()
    ecran.text('SERPENT ROND', 'CENTER', WHITE)
    ecran.subtitle('MENU : jouer', 'A/B : tourner', color=LIGHT)
    ecran.show()
    attendre_menu()


def nouvelle_pomme(serpent):
    """Nouvelle pomme dans le cercle, hors du serpent."""
    while True:
        pomme = (random.randint(0, LARGEUR_GRILLE - 1), random.randint(0, HAUTEUR_GRILLE - 1))
        if dans_cercle(pomme[0], pomme[1]) and pomme not in serpent:
            return pomme


def partie():
    """Une partie : rend le score à la fin."""
    serpent = [(LARGEUR_GRILLE // 2, HAUTEUR_GRILLE // 2)]  # de la tête à la queue
    direction = 0  # vers la droite
    pomme = nouvelle_pomme(serpent)
    score = 0

    while True:
        ecran.clear()

        # Lecture des boutons : un appui, un quart de tour
        if boutons.was_pressed('A'):
            direction = (direction + 1) % 4
        elif boutons.was_pressed('B'):
            direction = (direction + 3) % 4

        # Déplacement du serpent
        dx, dy = DIRECTIONS[direction]
        tete = (serpent[0][0] + dx, serpent[0][1] + dy)
        mange = tete == pomme

        # Collision avec soi-même ou sortie du cercle ? Si le serpent ne mange pas, sa
        # queue libère sa case à ce tour : elle ne compte pas.
        if not dans_cercle(tete[0], tete[1]) or (
            tete in serpent and (mange or tete != serpent[-1])
        ):
            return score  # partie perdue

        # Ajout de la nouvelle tête ; sans pomme, la queue s'en va
        serpent.insert(0, tete)
        if mange:
            score += 1
            if len(serpent) >= CASES_CERCLE:
                return score  # plus de place pour une pomme
            pomme = nouvelle_pomme(serpent)
        else:
            serpent.pop()

        # Score (en bas, dans le cercle : tracé en premier et en gris foncé, le serpent et
        # la pomme passent par-dessus)
        ecran.text(str(score), 'S', DARK)

        for x, y in serpent:
            dessiner_case(x, y, WHITE)
        dessiner_case(pomme[0], pomme[1], RED)

        ecran.show()
        sleep_ms(VITESSE_MS)


def ecran_fin(score):
    ecran.clear()
    ecran.text('PERDU !', 'N', WHITE)
    ecran.text('Score : {}'.format(score), 'CENTER', WHITE)
    # 15 caractères ne tiennent pas sur une ligne de l'écran rond de 240 px
    ecran.subtitle('MENU pour', 'rejouer', color=LIGHT)
    ecran.show()
    attendre_menu()


ecran_menu()
while True:
    ecran_fin(partie())
