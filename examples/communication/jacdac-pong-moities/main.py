"""Communication : Pong Jacdac, chacun sa moitié.

Un Pong pour deux où chacun défend la moitié du bord de l'écran rond : le joueur vert à gauche, le
joueur jaune à droite, comme leurs scores. Chacun déplace sa raquette, un arc, avec son curseur, du
bas au haut de sa moitié.

L'endroit où la balle touche la raquette choisit sa direction : au milieu elle repart vers le
centre, près d'un bout elle part de côté. Attention, elle peut alors revenir dans la même moitié !
Chaque renvoi l'accélère. Si elle sort de l'écran, celui dont c'est la moitié l'a manquée et
l'autre joueur gagne un point ; le premier à 5 gagne. Le bouton A de la carte relance une partie.

Les deux curseurs sont pareils : au démarrage, le programme demande à chaque joueur de bouger le
sien. `choose()` l'attache à sa raquette, quel que soit l'ordre des modules sur le câble.

Envoyer une image complète à l'écran de la V1c prend 74 ms environ. Pour aller plus vite, le
programme n'envoie (`show_rows()`) que les lignes où quelque chose bouge. La vitesse de la balle
se compte en pixels par seconde : elle ne dépend pas du nombre d'images. Un arc est
une suite de petits carrés dont les places sont calculées une fois au départ : le programme ne
redessine que ceux qui changent, c'est plus court que de tracer tout l'arc à chaque image.

Matériel : deux modules Slider de KittenBot, branchés sur le connecteur Jacdac de la carte.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.82.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme ; Ctrl-] quitte mpremote.
"""

from math import atan2, cos, degrees, radians, sin, sqrt
from random import randrange
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen, tone
from steami_screen import BLACK, GRAY, GREEN, WHITE, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import Slider, get_bus  # noqa: E402

get_bus()  # le bus Jacdac aussi demande un bloc de 4 Ko : avant de calculer les cases

GAGNE = 5  # points pour gagner
VERT, JAUNE = 0, 1  # à gauche, à droite
NOMS = ('Vert', 'Jaune')
COULEURS = (GREEN, YELLOW)
# Le tour de l'écran est coupé en 120 cases de 3 degrés, à partir du haut, dans le sens d'une
# montre : la moitié de droite va de 0 à 60, celle de gauche de 60 à 120.
CASES = 120
LONGUEUR = 16  # cases d'une raquette : 48 degrés
MARGE = LONGUEUR // 2 + 1  # la raquette atteint les bouts de sa moitié sans en sortir
CENTRE = ecran.width // 2
COTE = max(3, ecran.width // 40)  # côté du carré d'une case, en pixels
R = max(2, ecran.width // 60)  # rayon de la balle
RAYON = CENTRE - COTE  # du centre de l'écran au milieu d'une case
LIMITE = RAYON - COTE - R  # la balle touche une raquette à cette distance du centre
VITESSE = ecran.width * 0.4  # au départ, en pixels par seconde
H_SCORE = ecran.text_height()
Y_SCORE = CENTRE - H_SCORE // 2

boutons = Buttons()

# Le coin de chaque case, calculé une fois pour toutes.
COINS = []
for case in range(CASES):
    a = radians(case * 360 / CASES)
    x_case = CENTRE + RAYON * sin(a) - COTE / 2
    y_case = CENTRE - RAYON * cos(a) - COTE / 2
    COINS.append((int(x_case + 0.5), int(y_case + 0.5)))


def cases_arc(milieu):
    return range(milieu - LONGUEUR // 2, milieu + LONGUEUR // 2 + 1)


def colorier(cases, couleur):
    for case in cases:
        x, y = COINS[case]
        ecran.rect(x, y, COTE, COTE, couleur, fill=True)


def envoyer(cases):
    """Envoie à l'écran les lignes de ces cases."""
    if cases:
        hauts = [COINS[case][1] for case in cases]
        ecran.show_rows(min(hauts), max(hauts) - min(hauts) + COTE)


def deplacer(joueur, avant, apres):
    """Déplace une raquette : n'efface et n'envoie que les cases qui changent."""
    anciennes, nouvelles = cases_arc(avant), cases_arc(apres)
    quittees = [case for case in anciennes if case not in nouvelles]
    colorier(quittees, BLACK)
    colorier(nouvelles, COULEURS[joueur])
    envoyer(quittees)
    envoyer([case for case in nouvelles if case not in anciennes])


def placer(joueur, position):
    """La case du milieu de la raquette, pour un curseur de 0 (en bas) à 100 (en haut)."""
    # Arrondi au plus proche : au bout de sa course, le curseur donne 99,6 et non 100.
    chemin = int(position * (CASES // 2 - 2 * MARGE) / 100 + 0.5)
    if joueur == VERT:
        return CASES // 2 + MARGE + chemin
    return CASES // 2 - MARGE - chemin


def dessiner_terrain(scores, raquettes):
    """Ce que la balle peut effacer en passant : les scores, les raquettes et les repères."""
    for joueur, x in ((VERT, CENTRE * 2 // 3), (JAUNE, CENTRE * 4 // 3)):
        texte = str(scores[joueur])
        ecran.text(texte, (x - ecran.text_width(texte) // 2, Y_SCORE), COULEURS[joueur])
        colorier(cases_arc(raquettes[joueur]), COULEURS[joueur])
    # Deux traits, en haut et en bas, séparent les deux moitiés.
    ecran.rect(CENTRE - 1, 0, 2, 2 * COTE, GRAY, fill=True)
    ecran.rect(CENTRE - 1, ecran.height - 2 * COTE, 2, 2 * COTE, GRAY, fill=True)


def consigne(joueur):
    ecran.clear()
    ecran.title('GAUCHE' if joueur == VERT else 'DROITE')
    ecran.value(NOMS[joueur], color=COULEURS[joueur])
    ecran.subtitle('Bouger', 'son curseur')
    ecran.show()
    return 'Joueur {} : bouger son curseur'.format(NOMS[joueur].lower())


def jouer_balle(scores, joueur):
    """Joue une balle, lancée vers la moitié de joueur ; rend celui qui l'a manquée."""
    raquettes = [placer(VERT, 50), placer(JAUNE, 50)]
    ecran.clear()
    dessiner_terrain(scores, raquettes)
    ecran.show()
    x = y = CENTRE
    vitesse = VITESSE
    direction = radians((270 if joueur == VERT else 90) + randrange(-60, 61))
    vx, vy = vitesse * sin(direction), -vitesse * cos(direction)
    ancienne = 0  # la distance de la balle au centre, à l'image d'avant
    avant = ticks_ms()
    while True:
        # Avancer du temps écoulé, en secondes.
        maintenant = ticks_ms()
        duree = min(ticks_diff(maintenant, avant), 100) / 1000
        avant = maintenant
        haut = int(y) - R
        ecran.circle(int(x), int(y), R, BLACK, fill=True)
        x += vx * duree
        y += vy * duree

        for j in (VERT, JAUNE):
            position = curseurs[j].position()
            if position == position:  # nan : le curseur est débranché, la raquette attend
                nouvelle = placer(j, position)
                if nouvelle != raquettes[j]:
                    deplacer(j, raquettes[j], nouvelle)
                    raquettes[j] = nouvelle

        # La balle arrive au bord : la raquette de cette moitié est-elle là ?
        distance = sqrt((x - CENTRE) ** 2 + (y - CENTRE) ** 2)
        renvoyee = False
        if ancienne < LIMITE <= distance:
            joueur = VERT if x < CENTRE else JAUNE
            angle = degrees(atan2(x - CENTRE, CENTRE - y)) % 360  # 0 en haut
            ecart = angle * CASES / 360 - raquettes[joueur]  # du milieu de la raquette, en cases
            if abs(ecart) <= LONGUEUR / 2 + 1:
                x = CENTRE + LIMITE * sin(radians(angle))
                y = CENTRE - LIMITE * cos(radians(angle))
                distance = LIMITE
                vitesse = min(vitesse * 1.06, 3 * VITESSE)
                # Du milieu, elle repart vers le centre ; d'un bout, à 40 degrés de côté.
                direction = radians(angle + 180 - 80 * ecart / LONGUEUR)
                vx, vy = vitesse * sin(direction), -vitesse * cos(direction)
                renvoyee = True

        # Redessiner ce que la balle a pu effacer, puis la balle, et envoyer ces lignes.
        bas = max(haut, int(y) - R) + 2 * R
        haut = min(haut, int(y) - R)
        if max(ancienne, distance) >= LIMITE or (haut < Y_SCORE + H_SCORE and bas >= Y_SCORE):
            dessiner_terrain(scores, raquettes)
        ancienne = distance
        ecran.circle(int(x), int(y), R, WHITE, fill=True)
        ecran.show_rows(haut, bas - haut + 1)
        if distance > CENTRE + R:  # la balle est sortie de l'écran
            return joueur
        if renvoyee:
            tone(880 if joueur == VERT else 660, 30)
        sleep_ms(5)


curseurs = [Slider.choose(consigne(VERT)), Slider.choose(consigne(JAUNE))]

while True:
    scores = [0, 0]
    joueur = randrange(2)
    while max(scores) < GAGNE:
        joueur = jouer_balle(scores, joueur)  # la balle suivante va vers celui qui a manqué
        scores[1 - joueur] += 1
        tone(150, 400)
        sleep_ms(800)
    gagnant = 1 - joueur
    ecran.clear()
    ecran.title(NOMS[gagnant], color=COULEURS[gagnant])
    ecran.value('{}-{}'.format(scores[gagnant], scores[joueur]), color=COULEURS[gagnant])
    ecran.subtitle('gagne !', 'A : rejouer')
    ecran.show()
    boutons.was_pressed('A')  # oublier un appui fait pendant la partie
    while not boutons.was_pressed('A'):
        sleep_ms(50)
