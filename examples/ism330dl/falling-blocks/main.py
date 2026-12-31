"""Accéléromètre : les blocs qui tombent.

Un jeu de blocs piloté par l'accéléromètre. Des pièces de quatre carrés tombent dans une grille de
10 colonnes sur 20 lignes ; une ligne complète disparaît et rapporte des points (100, 300, 500 ou
800 pour 1 à 4 lignes, multipliés par le niveau). Toutes les 10 lignes, le niveau monte et les pièces
tombent plus vite. Une copie sombre de la pièce montre où elle va se poser, et le panneau de droite
donne le score (PTS), le niveau (NIV), les lignes faites (LIG) et la pièce suivante (SUI).
  - incliner la carte à gauche ou à droite : déplacer la pièce ;
  - secouer la carte, ou appuyer sur B : tourner la pièce ;
  - appuyer sur A : lâcher la pièce d'un coup ;
  - A sur l'écran d'accueil lance la partie, B relance une partie après la fin.
Quand une nouvelle pièce n'a plus de place en haut, la partie est finie. Boucle sans fin : Ctrl-C
arrête le programme. Il n'écrit rien sur la console série.

Matériel : l'accéléromètre ISM330DL de la carte (bus I2C interne, `0x6B`), les boutons A et B et
l'écran, sur toutes les révisions. Aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin est donné pour 128 px et mis à l'échelle avec
`ecran.u()`.

L'écran est créé avant l'accéléromètre, au début du programme : l'image demande un grand bloc de
mémoire.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

import random
from time import sleep_ms, ticks_diff, ticks_ms

from ism330dl import ISM330DL
from machine import I2C
from steami import Buttons, Screen
from steami_screen import BLACK, BLUE, DARK, GRAY, GREEN, LIGHT, RED, WHITE, YELLOW

# === Écran ===
ecran = Screen()
ecran.begin()  # réserve l'image en mémoire, au début du programme

# === Accéléromètre ===
i2c = I2C('I2CINT')
imu = ISM330DL(i2c)

# === Boutons ===
boutons = Buttons()
boutons.begin()

# === Paramètres du jeu ===
COLONNES = 10
LIGNES = 20
CASE = ecran.u(5)  # taille d'une case : 5 px sur 128 px, 9 px sur 240 px
GRILLE_X = ecran.u(25)  # position X de la grille (centrée pour l'écran rond)
GRILLE_Y = ecran.u(14)  # position Y de la grille (centrée pour l'écran rond)
SEUIL_INCLINAISON = 0.35  # inclinaison qui déplace la pièce (g)
SEUIL_SECOUSSE = 1.8  # accélération d'une secousse (g)
PAUSE_DEPLACEMENT = 180  # ms entre deux déplacements latéraux
PAUSE_ROTATION = 400  # ms entre deux rotations

# === Couleurs (RVB, en niveaux de gris sur le SSD1327) ===
COUL_FOND = BLACK
COUL_BORD = GRAY
COUL_TEXTE = WHITE
COUL_VALEUR = LIGHT
COUL_OMBRE = (51, 51, 51)  # niveau de gris 3 sur 15

# Couleurs des pièces, dans l'ordre de PIECES (barre, carré, bosse, marche droite, marche gauche,
# crochet gauche, crochet droit), après un 0 inutilisé (une case vide). Ce sont toutes des entrées
# de la palette de 16 couleurs de la V1c ; sur le SSD1327, ce sont les niveaux de gris 10, 12, 14,
# 8, 6, 15 et 9.
ORANGE = (255, 165, 0)
MAGENTA = (255, 85, 255)
COULEURS_PIECES = [BLACK, ORANGE, GREEN, YELLOW, RED, BLUE, WHITE, MAGENTA]

# === Pièces (quatre carrés chacune) ===
# Format : liste de rotations, chaque rotation = liste de (ligne, colonne)
PIECES = [
    # Barre : quatre carrés alignés.
    [[(0, 0), (0, 1), (0, 2), (0, 3)], [(0, 0), (1, 0), (2, 0), (3, 0)]],
    # Carré : deux sur deux.
    [[(0, 0), (0, 1), (1, 0), (1, 1)]],
    # Bosse : trois alignés, un au-dessus du milieu.
    [
        [(0, 1), (1, 0), (1, 1), (1, 2)],
        [(0, 0), (1, 0), (2, 0), (1, 1)],
        [(1, 0), (1, 1), (1, 2), (0, 1)],
        [(0, 1), (1, 1), (2, 1), (1, 0)],
    ],
    # Marche droite : deux et deux, la paire du haut décalée à droite.
    [[(0, 1), (0, 2), (1, 0), (1, 1)], [(0, 0), (1, 0), (1, 1), (2, 1)]],
    # Marche gauche : deux et deux, la paire du haut décalée à gauche.
    [[(0, 0), (0, 1), (1, 1), (1, 2)], [(0, 1), (1, 0), (1, 1), (2, 0)]],
    # Crochet gauche : trois alignés, un au-dessus du bout gauche.
    [
        [(0, 0), (1, 0), (1, 1), (1, 2)],
        [(0, 0), (0, 1), (1, 0), (2, 0)],
        [(1, 0), (1, 1), (1, 2), (0, 2)],
        [(0, 1), (1, 1), (2, 0), (2, 1)],
    ],
    # Crochet droit : trois alignés, un au-dessus du bout droit.
    [
        [(0, 2), (1, 0), (1, 1), (1, 2)],
        [(0, 0), (1, 0), (2, 0), (2, 1)],
        [(1, 0), (1, 1), (1, 2), (0, 0)],
        [(0, 0), (0, 1), (1, 1), (2, 1)],
    ],
]

# === État du jeu ===
grille = [[None] * COLONNES for _ in range(LIGNES)]
score = 0
niveau = 1
lignes_faites = 0
partie_finie = False

type_piece = 0
rotation_piece = 0
ligne_piece = 0
colonne_piece = 0
type_suivante = 0

derniere_chute = 0
dernier_deplacement = 0
derniere_rotation = 0
intervalle_chute = 600


def nouvelle_piece():
    global type_piece, rotation_piece, ligne_piece, colonne_piece, type_suivante, partie_finie
    type_piece = type_suivante
    type_suivante = random.randint(0, len(PIECES) - 1)
    rotation_piece = 0
    ligne_piece = 0
    colonne_piece = COLONNES // 2 - 2
    if not position_valide(ligne_piece, colonne_piece, rotation_piece):
        partie_finie = True


def cases(ligne, colonne, rotation, type_=None):
    if type_ is None:
        type_ = type_piece
    return [(ligne + r, colonne + c) for r, c in PIECES[type_][rotation % len(PIECES[type_])]]


def position_valide(ligne, colonne, rotation, type_=None):
    for r, c in cases(ligne, colonne, rotation, type_):
        if r < 0 or r >= LIGNES or c < 0 or c >= COLONNES:
            return False
        if grille[r][c]:
            return False
    return True


def poser_piece():
    global score, lignes_faites, niveau, intervalle_chute
    couleur = COULEURS_PIECES[type_piece + 1]
    for r, c in cases(ligne_piece, colonne_piece, rotation_piece):
        if 0 <= r < LIGNES and 0 <= c < COLONNES:
            grille[r][c] = couleur

    # Supprimer les lignes complètes
    pleines = [r for r in range(LIGNES) if all(grille[r])]
    for r in pleines:
        del grille[r]
        grille.insert(0, [None] * COLONNES)

    n = len(pleines)
    lignes_faites += n
    score += [0, 100, 300, 500, 800][n] * niveau
    niveau = lignes_faites // 10 + 1
    intervalle_chute = max(100, 600 - (niveau - 1) * 50)


def ligne_atterrissage():
    r = ligne_piece
    while position_valide(r + 1, colonne_piece, rotation_piece):
        r += 1
    return r


def dessiner_case(ligne, colonne, couleur):
    x = GRILLE_X + colonne * CASE
    y = GRILLE_Y + ligne * CASE
    ecran.rect(x, y, CASE - 1, CASE - 1, couleur, fill=True)


def dessiner_texte(texte, x, y, couleur):
    # x, y : coin haut gauche du premier caractère, en pixels réels
    ecran.text(texte, at=(x, y), color=couleur)


def dessiner_texte_centre(texte, y, couleur):
    # y en pixels d'un écran de 128 px ; les caractères font 8 px de large sur 128 et 240 px
    largeur_car = ecran.width // ecran.max_chars
    x = ecran.width // 2 - (len(texte) * largeur_car) // 2
    x = max(x, 0)
    dessiner_texte(texte, x, ecran.u(y), couleur)


def dessiner_jeu():
    ecran.clear(COUL_FOND)

    # Bord de la grille
    ecran.rect(GRILLE_X - 1, GRILLE_Y - 1, COLONNES * CASE + 2, LIGNES * CASE + 2, COUL_BORD)

    # Cases posées
    for r in range(LIGNES):
        for c in range(COLONNES):
            if grille[r][c]:
                dessiner_case(r, c, grille[r][c])

    # Ombre de la pièce, là où elle va se poser
    ra = ligne_atterrissage()
    if ra != ligne_piece:
        for r, c in cases(ra, colonne_piece, rotation_piece):
            if 0 <= r < LIGNES and 0 <= c < COLONNES:
                dessiner_case(r, c, COUL_OMBRE)

    # Pièce courante
    couleur = COULEURS_PIECES[type_piece + 1]
    for r, c in cases(ligne_piece, colonne_piece, rotation_piece):
        if 0 <= r < LIGNES and 0 <= c < COLONNES:
            dessiner_case(r, c, couleur)

    # === Panneau d'information à droite (décalages en pixels d'un écran de 128 px) ===
    px = GRILLE_X + COLONNES * CASE + ecran.u(4)
    py = GRILLE_Y

    # Score
    dessiner_texte('PTS', px, py, COUL_TEXTE)
    s = str(score)
    dessiner_texte(s[:5], px, py + ecran.u(10), COUL_VALEUR)

    # Niveau
    dessiner_texte('NIV', px, py + ecran.u(25), COUL_TEXTE)
    dessiner_texte(str(niveau), px, py + ecran.u(35), COUL_VALEUR)

    # Lignes
    dessiner_texte('LIG', px, py + ecran.u(50), COUL_TEXTE)
    dessiner_texte(str(lignes_faites), px, py + ecran.u(60), COUL_VALEUR)

    # Pièce suivante
    dessiner_texte('SUI', px, py + ecran.u(75), COUL_TEXTE)
    for r, c in cases(0, 0, 0, type_suivante):
        nx = px + c * (CASE - 1)
        ny = py + ecran.u(85) + r * (CASE - 1)
        ecran.rect(nx, ny, CASE - 2, CASE - 2, COULEURS_PIECES[type_suivante + 1], fill=True)

    ecran.show()


def dessiner_fin():
    ecran.clear()
    dessiner_texte_centre('FIN DE', 45, WHITE)
    dessiner_texte_centre('PARTIE', 57, WHITE)
    dessiner_texte_centre('PTS:' + str(score), 75, LIGHT)
    dessiner_texte_centre('B=rejouer', 95, DARK)
    ecran.show()


def dessiner_accueil():
    ecran.clear()
    dessiner_texte_centre('BLOCS TOMBANTS', 22, WHITE)
    dessiner_texte_centre('Pencher=bouger', 45, LIGHT)
    dessiner_texte_centre('Secouer=tourner', 57, LIGHT)
    dessiner_texte_centre('B=tourner', 69, LIGHT)
    dessiner_texte_centre('A=lacher', 81, LIGHT)
    dessiner_texte_centre('A pour jouer', 102, DARK)
    ecran.show()


def nouvelle_partie():
    global grille, score, niveau, lignes_faites, partie_finie
    global derniere_chute, dernier_deplacement, derniere_rotation, intervalle_chute, type_suivante
    grille = [[None] * COLONNES for _ in range(LIGNES)]
    score = 0
    niveau = 1
    lignes_faites = 0
    partie_finie = False
    intervalle_chute = 600
    type_suivante = random.randint(0, len(PIECES) - 1)
    nouvelle_piece()
    derniere_chute = ticks_ms()
    dernier_deplacement = ticks_ms()
    derniere_rotation = ticks_ms()


# === Écran d'accueil ===
dessiner_accueil()
while not boutons.is_pressed('A'):
    sleep_ms(50)
sleep_ms(200)

# === Début de la partie ===
nouvelle_partie()

# === Boucle principale ===
while True:
    maintenant = ticks_ms()

    if partie_finie:
        dessiner_fin()
        while not boutons.is_pressed('B'):
            sleep_ms(50)
        sleep_ms(200)
        nouvelle_partie()
        continue

    # Lecture de l'accéléromètre
    ax, ay, az = imu.acceleration_g()

    # Secousse -> rotation
    norme = (ax * ax + ay * ay + az * az) ** 0.5
    if norme > SEUIL_SECOUSSE and ticks_diff(maintenant, derniere_rotation) > PAUSE_ROTATION:
        nouvelle_rotation = (rotation_piece + 1) % len(PIECES[type_piece])
        if position_valide(ligne_piece, colonne_piece, nouvelle_rotation):
            rotation_piece = nouvelle_rotation
        derniere_rotation = maintenant

    # Inclinaison -> déplacement latéral
    if ticks_diff(maintenant, dernier_deplacement) > PAUSE_DEPLACEMENT:
        if ay > SEUIL_INCLINAISON:
            if position_valide(ligne_piece, colonne_piece + 1, rotation_piece):
                colonne_piece += 1
            dernier_deplacement = maintenant
        elif ay < -SEUIL_INCLINAISON:
            if position_valide(ligne_piece, colonne_piece - 1, rotation_piece):
                colonne_piece -= 1
            dernier_deplacement = maintenant

    # Bouton A -> chute immédiate
    if boutons.is_pressed('A'):
        while position_valide(ligne_piece + 1, colonne_piece, rotation_piece):
            ligne_piece += 1
        poser_piece()
        nouvelle_piece()
        derniere_chute = maintenant
        sleep_ms(150)

    # Bouton B -> rotation
    if boutons.is_pressed('B') and ticks_diff(maintenant, derniere_rotation) > PAUSE_ROTATION:
        nouvelle_rotation = (rotation_piece + 1) % len(PIECES[type_piece])
        if position_valide(ligne_piece, colonne_piece, nouvelle_rotation):
            rotation_piece = nouvelle_rotation
        derniere_rotation = maintenant
        sleep_ms(150)

    # Chute automatique
    if ticks_diff(maintenant, derniere_chute) > intervalle_chute:
        if position_valide(ligne_piece + 1, colonne_piece, rotation_piece):
            ligne_piece += 1
        else:
            poser_piece()
            nouvelle_piece()
        derniere_chute = maintenant

    dessiner_jeu()
    sleep_ms(30)
