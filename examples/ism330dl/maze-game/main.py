"""Accéléromètre : le labyrinthe à incliner.

Un labyrinthe tiré au hasard se parcourt en inclinant la carte. À l'arrivée, le score dépend de
la distance à un chemin parfait, calculé avec l'algorithme de Dijkstra : 1000 points pour le
chemin le plus court, moins pour chaque pas en trop. Puis un nouveau labyrinthe commence.
  - incliner la carte vers l'avant : monter ;
  - incliner la carte vers l'arrière : descendre ;
  - incliner la carte à gauche : aller à gauche ;
  - incliner la carte à droite : aller à droite.
Le joueur est le disque blanc, parti en haut à gauche ; l'arrivée est le disque gris, en bas à
droite. Le titre de l'écran donne le nombre de pas faits (P) et le meilleur nombre possible (M).
La console série (`mpremote`) écrit seulement le démarrage :
  Le labyrinthe démarre...
Boucle sans fin : Ctrl-C arrête le programme, efface l'écran et met l'accéléromètre en veille.

Matériel : l'accéléromètre ISM330DL de la carte (bus I2C interne, `0x6B`) et l'écran, sur toutes
les révisions. Aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le labyrinthe est dimensionné pour que ses quatre coins
restent dans l'écran rond.

L'écran est créé avant l'accéléromètre, au début du programme : l'image demande un grand bloc de
mémoire.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-] quitte mpremote.
"""

import random
from time import sleep_ms

import micropython
from ism330dl import ISM330DL
from machine import I2C
from steami import Screen
from steami_screen import GRAY, LIGHT, WHITE

# =============================================================================
# === Écran ===================================================================
# =============================================================================

ecran = Screen()
ecran.begin()  # réserve l'image en mémoire, au début du programme

# =============================================================================
# === Accéléromètre ===========================================================
# =============================================================================

i2c = I2C('I2CINT')
imu = ISM330DL(i2c)

# =============================================================================
# === Constantes du jeu =======================================================
# =============================================================================

NB_COLONNES = 11  # Doit être impair
NB_LIGNES = 11  # Doit être impair
LIGNE_ENTREE = 1
COLONNE_ENTREE = 1
LIGNE_SORTIE = NB_LIGNES - 2
COLONNE_SORTIE = NB_COLONNES - 2
PAUSE_DEPLACEMENT_MS = 200  # Pause entre deux déplacements, en millisecondes
SEUIL_INCLINAISON = 0.3  # Inclinaison minimale (en g) pour déclencher un déplacement

# Types de case
MUR = 0
CHEMIN = 1

# Directions : (écart de ligne, écart de colonne)
HAUT = (-1, 0)
BAS = (1, 0)
GAUCHE = (0, -1)
DROITE = (0, 1)
AUCUNE = (0, 0)

# Disposition de l'écran. Le compteur de pas est le titre : ecran.title() écrit un texte court
# (11 caractères au plus sur 128 px) sur la rangée N, à u(20) du haut et d'une ligne de texte de
# haut. Le labyrinthe commence juste dessous, centré horizontalement, avec les plus grandes cases
# qui gardent ses quatre coins dans l'écran rond : des cases de 7 px à partir de y = 30 sur
# 128 px, de 14 px à partir de y = 56 sur 240 px.
Y_SUR = ecran.u(20) + ecran.text_height() + ecran.u(2)


def labyrinthe_tient(case):
    """Vrai quand un labyrinthe de cases de `case` px, à partir de Y_SUR, tient dans le cercle."""
    cy = ecran.center[1]
    diametre = 2 * ecran.radius
    largeur = case * NB_COLONNES
    for y in (Y_SUR, Y_SUR + case * NB_LIGNES):
        if largeur * largeur + 4 * (y - cy) * (y - cy) > diametre * diametre:
            return False
    return True


TAILLE_CASE = ecran.u(90) // NB_COLONNES
while not labyrinthe_tient(TAILLE_CASE):
    TAILLE_CASE -= 1
X_SUR = (ecran.width - TAILLE_CASE * NB_COLONNES) // 2

# =============================================================================
# === Génération du labyrinthe (parcours en profondeur) =======================
# =============================================================================


def generer_labyrinthe(largeur, hauteur):
    """Génère un labyrinthe parfait par parcours en profondeur avec retour arrière.

    Rend une liste de listes de valeurs MUR/CHEMIN.
    La largeur et la hauteur doivent être impaires.
    """
    labyrinthe = [[MUR] * largeur for _ in range(hauteur)]

    def creuser(ligne, colonne):
        labyrinthe[ligne][colonne] = CHEMIN
        directions = [(-2, 0), (2, 0), (0, -2), (0, 2)]
        # Mélanger les directions
        for i in range(len(directions) - 1, 0, -1):
            j = random.randint(0, i)
            directions[i], directions[j] = directions[j], directions[i]
        for dl, dc in directions:
            nl, nc = ligne + dl, colonne + dc
            if 0 <= nl < hauteur and 0 <= nc < largeur and labyrinthe[nl][nc] == MUR:
                labyrinthe[ligne + dl // 2][colonne + dc // 2] = CHEMIN
                creuser(nl, nc)

    creuser(1, 1)
    return labyrinthe


# =============================================================================
# === Plus court chemin (Dijkstra) ============================================
# =============================================================================


def dijkstra(labyrinthe, ligne_depart, colonne_depart, ligne_arrivee, colonne_arrivee):
    """Cherche la longueur du plus court chemin du départ à l'arrivée.

    Rend le nombre de pas du chemin optimal, ou -1 s'il n'y a pas de chemin.
    """
    hauteur = len(labyrinthe)
    largeur = len(labyrinthe[0])
    INFINI = 999999
    distance = [[INFINI] * largeur for _ in range(hauteur)]
    distance[ligne_depart][colonne_depart] = 0
    file = [(0, ligne_depart, colonne_depart)]

    while file:
        # Chercher le nœud de distance minimale
        i_min = 0
        for i in range(1, len(file)):
            if file[i][0] < file[i_min][0]:
                i_min = i
        cout, ligne, colonne = file.pop(i_min)

        if ligne == ligne_arrivee and colonne == colonne_arrivee:
            return cout
        if cout > distance[ligne][colonne]:
            continue

        for dl, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nl, nc = ligne + dl, colonne + dc
            if 0 <= nl < hauteur and 0 <= nc < largeur and labyrinthe[nl][nc] == CHEMIN:
                nouveau_cout = cout + 1
                if nouveau_cout < distance[nl][nc]:
                    distance[nl][nc] = nouveau_cout
                    file.append((nouveau_cout, nl, nc))

    return -1


def calculer_score(pas_joueur, pas_optimal, score_max=1000):
    """Calcule le score du joueur selon l'efficacité de son chemin.

    Rend un score entre 0 et score_max.
    Chemin parfait = score_max. Le score baisse quand le joueur fait plus de pas.
    """
    if pas_optimal <= 0:
        return 0
    if pas_joueur <= pas_optimal:
        return score_max
    return max(0, int(score_max * pas_optimal / pas_joueur))


# =============================================================================
# === Lecture de l'accéléromètre ==============================================
# =============================================================================


def lire_direction():
    ax, ay, _ = imu.acceleration_g()
    ax = -ax  # Inverser l'axe avant/arrière
    abs_x = ax if ax >= 0 else -ax
    abs_y = ay if ay >= 0 else -ay

    if abs_x < SEUIL_INCLINAISON and abs_y < SEUIL_INCLINAISON:
        return AUCUNE
    if abs_x >= abs_y:
        return BAS if ax > 0 else HAUT
    return DROITE if ay > 0 else GAUCHE


# =============================================================================
# === Dessin ==================================================================
# =============================================================================


def case_vers_pixel(ligne, colonne):
    """Convertit les coordonnées d'une case du labyrinthe en coordonnées de pixel."""
    return X_SUR + colonne * TAILLE_CASE, Y_SUR + ligne * TAILLE_CASE


@micropython.native
def dessiner_labyrinthe(labyrinthe):
    """Dessine tous les murs du labyrinthe en rectangles pleins."""
    for ligne in range(len(labyrinthe)):
        for colonne in range(len(labyrinthe[0])):
            x, y = case_vers_pixel(ligne, colonne)
            if labyrinthe[ligne][colonne] == MUR:
                ecran.rect(x, y, TAILLE_CASE, TAILLE_CASE, LIGHT, fill=True)


def dessiner_joueur(ligne, colonne):
    """Dessine le joueur en disque blanc."""
    x, y = case_vers_pixel(ligne, colonne)
    cx = x + TAILLE_CASE // 2
    cy = y + TAILLE_CASE // 2
    ecran.circle(cx, cy, TAILLE_CASE // 2 - 1, WHITE, fill=True)


def dessiner_arrivee(ligne, colonne):
    """Dessine l'arrivée en disque gris."""
    x, y = case_vers_pixel(ligne, colonne)
    cx = x + TAILLE_CASE // 2
    cy = y + TAILLE_CASE // 2
    ecran.circle(cx, cy, TAILLE_CASE // 2 - 1, GRAY, fill=True)


def afficher(labyrinthe, ligne_joueur, colonne_joueur, pas, optimal):
    """Image complète : labyrinthe, arrivée, joueur et compteur."""
    ecran.clear()
    dessiner_labyrinthe(labyrinthe)
    dessiner_arrivee(LIGNE_SORTIE, COLONNE_SORTIE)
    dessiner_joueur(ligne_joueur, colonne_joueur)
    ecran.title(f'P:{pas} M:{optimal}')
    ecran.show()


# =============================================================================
# === Écrans ==================================================================
# =============================================================================


def afficher_accueil():
    """Affiche l'écran d'accueil."""
    ecran.clear()
    ecran.title('LABYRINTHE')
    ecran.face('happy')
    ecran.subtitle('Incliner !')
    ecran.show()
    sleep_ms(2000)


def afficher_victoire(pas, optimal):
    """Affiche l'écran de victoire avec le score."""
    score = calculer_score(pas, optimal)
    ecran.clear()
    ecran.title('GAGNE !')
    ecran.value(str(score), unit='pts')
    ecran.subtitle(f'Pas : {pas}', f'Meilleur : {optimal}')
    ecran.show()
    sleep_ms(5000)


# =============================================================================
# === Boucle principale du jeu ================================================
# =============================================================================


def jouer():
    """Génère un nouveau labyrinthe et joue une partie complète.

    Rend la main quand le joueur atteint l'arrivée.
    """
    labyrinthe = generer_labyrinthe(NB_COLONNES, NB_LIGNES)
    optimal = dijkstra(labyrinthe, LIGNE_ENTREE, COLONNE_ENTREE, LIGNE_SORTIE, COLONNE_SORTIE)

    ligne_joueur = LIGNE_ENTREE
    colonne_joueur = COLONNE_ENTREE
    pas = 0

    afficher_accueil()

    while True:
        afficher(labyrinthe, ligne_joueur, colonne_joueur, pas, optimal)

        direction = lire_direction()
        if direction != AUCUNE:
            dl, dc = direction
            nl = ligne_joueur + dl
            nc = colonne_joueur + dc
            if 0 <= nl < NB_LIGNES and 0 <= nc < NB_COLONNES and labyrinthe[nl][nc] == CHEMIN:
                ligne_joueur = nl
                colonne_joueur = nc
                pas += 1

        if ligne_joueur == LIGNE_SORTIE and colonne_joueur == COLONNE_SORTIE:
            afficher_victoire(pas, optimal)
            return

        sleep_ms(PAUSE_DEPLACEMENT_MS)


# =============================================================================
# === Point d'entrée ==========================================================
# =============================================================================

print('Le labyrinthe démarre...')

try:
    while True:
        jouer()
except KeyboardInterrupt:
    print('\nLabyrinthe arrêté.')
finally:
    ecran.clear()
    ecran.show()
    imu.power_off()
