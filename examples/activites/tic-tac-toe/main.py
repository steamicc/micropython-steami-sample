"""Activité « Puissance 4 dans un cercle » (le dossier garde le nom tic-tac-toe).

Deux joueurs, Croix (rouge) contre Rond (jaune), sur un plateau de 7 colonnes et 6 lignes
limité au disque de l'écran. Le premier qui aligne 4 jetons (ligne, colonne ou diagonale)
gagne. Les colonnes et les lignes sont numérotées autour du plateau, et un curseur indique
la colonne courante.

Boutons :
  A     déplace le curseur d'une colonne vers la droite
  B     déplace le curseur d'une colonne vers la gauche
  MENU  lâche le jeton ; démarre la partie et la relance après la fin.
Les joueurs jouent à tour de rôle, la Croix commence.

Matériel : écran de la carte (SSD1327 128x128 sur V1a et V1b, GC9A01 rond 240x240 sur V1c)
et boutons A, B et MENU. Aucun capteur.

Une case fait 12 pixels sur 128 px (V1a, V1b) et 22 sur l'écran rond de 240 px (V1c) ; les
traits font `ecran.k` pixels (1 ou 2).

Comme le croquis Arduino de même nom : MENU sur une colonne pleine ne pose rien et laisse
la main au même joueur ; un plateau plein sans vainqueur finit la partie sur « Égalité ! » ;
un appui compte une fois, même si le bouton reste enfoncé.

Lancer : `mpremote soft-reset mount . repl`, puis `import main` à l'invite, puis appuyer sur MENU.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

from time import sleep_ms

from steami import Buttons, Screen
from steami_screen import BLACK, LIGHT, RED, WHITE, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

# --- Constantes ---
COLONNES = 7
LIGNES = 6
CASE = ecran.u(12)  # pixels par case (12 sur 128 px, 22 sur 240 px)
CENTRE_X, CENTRE_Y = ecran.center
RAYON = ecran.radius
TRAIT = ecran.k  # épaisseur des traits : 1 sur 128 px, 2 sur 240 px
CROIX = 1
ROND = 2
NUL = 3  # match nul : plateau plein, pas de vainqueur

# Coordonnées du plateau centré
DECALAGE_X = (ecran.width - COLONNES * CASE) // 2
DECALAGE_Y = (ecran.height - LIGNES * CASE) // 2


def attendre_menu():
    """Attend un appui sur MENU (un appui fait avant ne compte pas)."""
    while boutons.wait_for_press() != 'MENU':
        pass


def dans_cercle(px, py):
    dx = px - CENTRE_X
    dy = py - CENTRE_Y
    return dx * dx + dy * dy <= RAYON * RAYON


def dessiner_case(x, y, joueur):
    px = DECALAGE_X + x * CASE
    py = DECALAGE_Y + y * CASE
    if not dans_cercle(px + CASE // 2, py + CASE // 2):
        return
    fin = CASE - 1
    if joueur == CROIX:
        # TRAIT diagonales parallèles, dans la case
        for d in range(TRAIT):
            ecran.line(px + d, py, px + fin, py + fin - d, RED)
            ecran.line(px + d, py + fin, px + fin, py + d, RED)
    elif joueur == ROND:
        # anneau de TRAIT pixels : disque plein, puis son intérieur effacé
        r = CASE // 2 - 1
        cx = px + CASE // 2
        cy = py + CASE // 2
        ecran.circle(cx, cy, r, YELLOW, fill=True)
        ecran.circle(cx, cy, r - TRAIT, BLACK, fill=True)


def dessiner_curseur(col):
    py_haut = DECALAGE_Y - ecran.u(2)
    py_bas = DECALAGE_Y + LIGNES * CASE + ecran.u(1)
    for i in range(CASE):
        px = DECALAGE_X + col * CASE + i
        # traits de TRAIT pixels : vers le haut au-dessus du plateau, vers le bas en dessous
        if dans_cercle(px, py_haut):
            ecran.rect(px, py_haut - TRAIT + 1, 1, TRAIT, WHITE, fill=True)
        if dans_cercle(px, py_bas):
            ecran.rect(px, py_bas, 1, TRAIT, WHITE, fill=True)


def dessiner_numeros():
    # Chiffres de 8 pixels de large et ecran.text_height() de haut (8x8 sur 128 px, Spleen
    # 8x16 sur 240 px), centrés sur leur case
    haut_chiffre = ecran.text_height()
    # Colonnes (numéros en haut, à TRAIT pixels au-dessus du trait du curseur)
    py = DECALAGE_Y - ecran.u(2) - 2 * TRAIT + 1 - haut_chiffre
    for col in range(COLONNES):
        px = DECALAGE_X + col * CASE + (CASE - 8) // 2
        ecran.text(str(col + 1), (px, py), WHITE)
    # Lignes (numéros à gauche, à 2 x TRAIT pixels du plateau)
    px = DECALAGE_X - 8 - 2 * TRAIT
    for ligne in range(LIGNES):
        py = DECALAGE_Y + ligne * CASE + (CASE - haut_chiffre) // 2
        ecran.text(str(ligne + 1), (px, py), WHITE)


def aligne(plateau, x, y, dx, dy, joueur):
    """Vrai si les 4 cases depuis (x, y) dans la direction (dx, dy) sont au joueur."""
    for i in range(4):
        if plateau[y + i * dy][x + i * dx] != joueur:
            return False
    return True


def vainqueur(plateau):
    for y in range(LIGNES):
        for x in range(COLONNES):
            joueur = plateau[y][x]
            if joueur == 0:
                continue
            # Horizontal
            if x + 3 < COLONNES and aligne(plateau, x, y, 1, 0, joueur):
                return joueur
            # Vertical
            if y + 3 < LIGNES and aligne(plateau, x, y, 0, 1, joueur):
                return joueur
            # Diagonale vers le bas à droite
            if x + 3 < COLONNES and y + 3 < LIGNES and aligne(plateau, x, y, 1, 1, joueur):
                return joueur
            # Diagonale vers le haut à droite
            if x + 3 < COLONNES and y - 3 >= 0 and aligne(plateau, x, y, 1, -1, joueur):
                return joueur
    return 0


def plateau_plein(plateau):
    """Vrai si la ligne du haut est pleine : plus aucun jeton ne peut entrer."""
    return 0 not in plateau[0]


def partie():
    """Une partie : rend le vainqueur, ou NUL pour un match nul."""
    plateau = [[0] * COLONNES for _ in range(LIGNES)]
    joueur_courant = CROIX
    col_curseur = 0
    gagnant = 0

    while not gagnant:
        ecran.clear()

        # Plateau et numéros
        dessiner_numeros()
        for y in range(LIGNES):
            for x in range(COLONNES):
                dessiner_case(x, y, plateau[y][x])

        dessiner_curseur(col_curseur)

        ecran.show()
        sleep_ms(50)

        # Lecture des boutons
        if boutons.was_pressed('A'):
            col_curseur = (col_curseur + 1) % COLONNES
        if boutons.was_pressed('B'):
            col_curseur = (col_curseur - 1) % COLONNES
        if boutons.was_pressed('MENU'):
            # Pose le jeton dans la case libre la plus basse de la colonne
            for y in range(LIGNES - 1, -1, -1):
                if plateau[y][col_curseur] == 0:
                    plateau[y][col_curseur] = joueur_courant
                    gagnant = vainqueur(plateau)
                    if not gagnant and plateau_plein(plateau):
                        gagnant = NUL
                    joueur_courant = ROND if joueur_courant == CROIX else CROIX
                    break

    return gagnant


def ecran_fin(gagnant):
    ecran.clear()
    if gagnant == CROIX:
        ecran.text('Croix gagne !', 'CENTER', WHITE)
    elif gagnant == ROND:
        ecran.text('Rond gagne !', 'CENTER', WHITE)
    else:
        ecran.text('Égalité !', 'CENTER', WHITE)
    # 15 caractères ne tiennent pas sur une ligne de l'écran rond de 240 px
    ecran.subtitle('MENU pour', 'rejouer', color=LIGHT)
    ecran.show()
    attendre_menu()


def ecran_menu():
    ecran.clear()
    ecran.text('Puissance 4', 'CENTER', WHITE)
    ecran.subtitle('MENU : jouer', color=LIGHT)
    ecran.show()
    attendre_menu()


ecran_menu()
while True:
    ecran_fin(partie())
