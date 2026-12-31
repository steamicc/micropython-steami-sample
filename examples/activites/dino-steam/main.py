"""Activité « Dino Steam » : une course sans fin.

Le personnage STeaMi saute par-dessus des cactus qui arrivent de plus en plus vite. Chaque
cactus passé donne un point ; le score s'affiche en bas. Au démarrage, un écran d'accueil
attend MENU.

Boutons :
  A     petit saut
  B     grand saut
  MENU  démarre la partie, la met en pause (« Pause » s'affiche, un nouvel appui la
        reprend) et la relance après le game over.

Matériel : écran de la carte (SSD1327 128x128 sur V1a et V1b, GC9A01 rond 240x240 sur V1c)
et boutons A, B et MENU. Aucun capteur.

Le jeu calcule en unités de 128 px ; `ecran.u()` les convertit en pixels réels. Un pixel de
sprite fait `ecran.k` pixels de côté (1 sur 128 px, 2 sur l'écran rond de 240 px).

Comme le croquis Arduino de même nom : « Pause » s'affiche dès l'appui sur MENU, un appui
sur MENU fait pour démarrer ne met plus aussitôt le jeu en pause, et un appui bref sur A ou
B entre deux images n'est pas perdu. La collision reste celle de l'original (seuil y > 70) :
le personnage perd déjà quand son pied passe jusqu'à 3 unités au-dessus du cactus.

Lancer : `mpremote soft-reset mount . repl`, puis `import main` à l'invite, puis appuyer sur MENU.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

from time import sleep_ms

from steami import Buttons, Screen
from steami_screen import DARK, GREEN, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

# Bitmaps : une ligne par octet, le bit de poids fort à gauche
BITMAP_STEAMI = bytes(
    [
        0b00111100,
        0b01111110,
        0b11111111,
        0b11011101,
        0b10101010,
        0b11111111,
        0b11111111,
        0b01111110,
        0b00111100,
        0b01111110,
        0b11111111,
    ]
)

BITMAP_CACTUS = bytes(
    [
        0b00100000,
        0b00101000,
        0b10111000,
        0b11100000,
        0b00100000,
        0b00100000,
    ]
)

# Constantes (en unités de 128 px)
SOL_Y = 78
STEAMI_X = 20
SAUT_PETIT = -5
SAUT_GRAND = -6

# Limites de la difficulté
VITESSE_CACTUS_MAX = 6.0
VITESSE_INCREMENT = 0.15
GRAVITE_MAX = 1.5
POS_MIN = -10

# Mise à l'échelle : un pixel de sprite fait PIX pixels réels, le sol est à SOL_PX
PIX = ecran.k
SOL_PX = ecran.u(90)


def dessiner_bitmap(bitmap, x, y, couleur):
    # chaque bit à 1 devient un carré de PIX x PIX pixels
    for ligne, octet in enumerate(bitmap):
        for col in range(8):
            if octet & (0x80 >> col):
                ecran.rect(x + col * PIX, y + ligne * PIX, PIX, PIX, couleur, fill=True)


def dessiner_fond():
    ecran.clear()
    ecran.rect(0, SOL_PX, ecran.width, PIX, WHITE, fill=True)


def dessiner_steami(x, y):
    # x, y en unités de 128 px ; le bas du sprite garde sa hauteur au-dessus du sol
    py = SOL_PX - ecran.u(90 - len(BITMAP_STEAMI) - y) - len(BITMAP_STEAMI) * PIX
    dessiner_bitmap(BITMAP_STEAMI, ecran.u(x), py, WHITE)


def dessiner_cactus(x):
    # x en unités de 128 px (flottant accepté : ecran.u() rend un entier)
    dessiner_bitmap(BITMAP_CACTUS, ecran.u(x), SOL_PX - len(BITMAP_CACTUS) * PIX, GREEN)


def attendre_menu():
    """Attend un appui sur MENU (un appui fait avant ne compte pas)."""
    while boutons.wait_for_press() != 'MENU':
        pass


def appui(nom):
    """Un bouton compte s'il est tenu, ou s'il a été appuyé depuis l'image d'avant."""
    vu = boutons.was_pressed(nom)
    return vu or boutons.is_pressed(nom)


def ecran_menu():
    ecran.clear()
    ecran.text('Dino Steam', 'CENTER', WHITE)
    ecran.subtitle('MENU : jouer', 'A/B : sauter', color=DARK)
    ecran.show()
    attendre_menu()


def partie():
    """Une partie : rend le score quand le personnage touche un cactus."""
    pos_cactus = 120.0  # flottant pour une vitesse décimale
    y_steami = SOL_Y
    vitesse_y = 0.0
    points = 0

    # Variables dynamiques
    vitesse_cactus = 1.0  # unités par image
    gravite = 0.5

    while True:
        dessiner_fond()

        # Déplacement du cactus
        pos_cactus -= vitesse_cactus
        if pos_cactus < POS_MIN:
            pos_cactus = 128.0
            points += 1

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
        y_steami += vitesse_y
        vitesse_y += gravite

        if y_steami > SOL_Y:
            y_steami = SOL_Y
            vitesse_y = 0.0

        dessiner_steami(STEAMI_X, int(y_steami))

        # Score
        ecran.text(str(points), 'S', WHITE)

        # Collision (en entiers pour comparer correctement)
        cactus_x = int(pos_cactus)
        if STEAMI_X + 8 > cactus_x and STEAMI_X < cactus_x + 5 and y_steami > 70:
            return points  # perdu : rend le score

        # Pause
        if boutons.was_pressed('MENU'):
            ecran.text('Pause', 'N', WHITE)
            ecran.show()
            attendre_menu()

        ecran.show()
        sleep_ms(20)  # réduire cette valeur pour accélérer le jeu


def ecran_fin(points):
    ecran.clear()
    ecran.text('PERDU !', 'N', WHITE)
    ecran.text('Score : {}'.format(points), 'CENTER', WHITE)
    # 15 caractères ne tiennent pas sur une ligne de l'écran rond de 240 px
    ecran.subtitle('MENU pour', 'rejouer', color=DARK)
    ecran.show()
    attendre_menu()


ecran_menu()
while True:
    ecran_fin(partie())
