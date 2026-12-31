"""Communication : Pong Jacdac à deux joueurs.

Un Pong pour deux, sur tout l'écran rond : la raquette verte est en haut, la jaune en bas. Il est
fait pour deux curseurs, un par joueur. Avec un seul curseur, le joueur vert prend le bouton
rotatif.

La balle rebondit sur les bords du disque et accélère à chaque renvoi. L'endroit où elle touche la
raquette choisit sa direction : au milieu elle repart droit, près d'un bout elle part de côté. Une
balle manquée donne un point à l'autre joueur ; le premier à 5 gagne. Le bouton A de la carte
relance une partie.

Les deux curseurs sont pareils : au démarrage, le programme demande à chaque joueur de bouger le
sien. `choose()` l'attache à sa raquette, quel que soit l'ordre des modules sur le câble.

Envoyer une image complète à l'écran de la V1c prend 74 ms environ. Pour aller plus vite, le
programme n'envoie (`show_rows()`) que les lignes où quelque chose bouge. La vitesse de la balle
se compte en pixels par seconde : elle ne dépend pas du nombre d'images.

Matériel : deux modules Slider de KittenBot (conseillé), ou un Slider et un Rotary Button, branchés
sur le connecteur Jacdac de la carte.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.82.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme ; Ctrl-] quitte mpremote.
"""

from math import cos, sin, sqrt
from random import choice
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen, tone
from steami_screen import BLACK, DARK, GREEN, WHITE, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import RotaryButton, Slider, get_bus  # noqa: E402

GAGNE = 5  # points pour gagner
CENTRE = ecran.width // 2
RAYON = CENTRE - 1  # le terrain : tout le disque
R = max(2, ecran.width // 60)  # rayon de la balle
LIMITE = RAYON - R - 2  # la balle rebondit quand elle est à cette distance du centre
LARGEUR = ecran.width // 5  # les raquettes
EPAISSEUR = max(3, ecran.width // 60)
BAS = CENTRE + RAYON * 7 // 10  # le haut de la raquette du bas
HAUT = 2 * CENTRE - BAS - EPAISSEUR  # le haut de la raquette du haut, en symétrie
DEMI = int(sqrt(RAYON**2 - (BAS + EPAISSEUR - CENTRE) ** 2)) - 2  # du centre au bord, là
GAUCHE = CENTRE - DEMI  # les raquettes vont de GAUCHE à DROITE
DROITE = CENTRE + DEMI - LARGEUR
CRAN = ecran.width // 24  # pixels par cran du bouton rotatif
VITESSE = ecran.width * 0.45  # au départ, en pixels par seconde
H_SCORE = ecran.text_height()
Y_SCORE = CENTRE - H_SCORE // 2

BOUGER = 0x1F274746  # le service Jacdac d'un curseur
boutons = Buttons()


def consigne(nom, couleur):
    ecran.clear()
    ecran.title('PONG')
    ecran.value(nom, color=couleur)
    ecran.subtitle('Bouger', 'son curseur')
    ecran.show()
    return 'Joueur {} : bouger son curseur'.format(nom.lower())


def choisir_modules():
    """Le module de chaque joueur (1 : en bas, -1 : en haut) : deux curseurs, ou un seul."""
    bas = Slider.choose(consigne('Jaune', YELLOW))
    curseurs = [appareil for appareil in get_bus().devices() if BOUGER in appareil.services]
    if len(curseurs) > 1:
        return {1: bas, -1: Slider.choose(consigne('Vert', GREEN))}
    return {1: bas, -1: RotaryButton()}


def ecrire_scores(jaune, vert):
    # Le vert à gauche, le jaune à droite, à mi-hauteur.
    for score, x, couleur in ((vert, CENTRE // 3, GREEN), (jaune, CENTRE * 5 // 3, YELLOW)):
        ecran.text(str(score), (x - ecran.text_width('0') // 2, Y_SCORE), couleur)


def rebondir(x, y, vx, vy):
    """Rebond sur le bord rond : la vitesse se retourne le long du rayon."""
    nx, ny = x - CENTRE, y - CENTRE
    distance = sqrt(nx * nx + ny * ny)
    nx, ny = nx / distance, ny / distance
    vers_le_bord = vx * nx + vy * ny
    if vers_le_bord > 0:
        vx -= 2 * vers_le_bord * nx
        vy -= 2 * vers_le_bord * ny
    vitesse = sqrt(vx * vx + vy * vy)
    if abs(vy) < vitesse / 4:  # presque à plat, elle n'irait plus vers un joueur
        vy = vitesse / 4 if vy > 0 else -vitesse / 4
    return CENTRE + nx * LIMITE, CENTRE + ny * LIMITE, vx, vy


def jouer_balle(jaune, vert, sens):
    """Joue une balle, lancée vers le bas (sens 1) ou le haut (-1) ; rend le côté qui l'a manquée."""
    ecran.clear()
    ecran.circle(CENTRE, CENTRE, RAYON, DARK)
    ecrire_scores(jaune, vert)
    ecran.show()
    raquettes = {1: CENTRE - LARGEUR // 2, -1: CENTRE - LARGEUR // 2}  # 1 : en bas, -1 : en haut
    lignes = {1: BAS, -1: HAUT}
    couleurs = {1: YELLOW, -1: GREEN}
    lues = {cote: module.position() for cote, module in modules.items()}
    x, y = CENTRE, CENTRE
    vitesse = VITESSE
    vx, vy = vitesse * choice((-0.5, 0.5)), vitesse * 0.85 * sens
    manquee = False
    avant = ticks_ms()
    while True:
        # Effacer ce qui va bouger.
        haut = int(y) - R
        ecran.circle(int(x), int(y), R, BLACK, fill=True)
        for cote in (1, -1):
            ecran.rect(raquettes[cote], lignes[cote], LARGEUR, EPAISSEUR, BLACK, fill=True)

        # Avancer du temps écoulé, en secondes.
        maintenant = ticks_ms()
        duree = min(ticks_diff(maintenant, avant), 100) / 1000
        avant = maintenant
        for cote, module in modules.items():
            position = module.position()
            if position != position:  # nan : le module est débranché, la raquette attend
                continue
            if isinstance(module, Slider):
                raquettes[cote] = GAUCHE + int(position * (DROITE - GAUCHE) / 100)
            elif lues[cote] == lues[cote]:
                nouvelle = raquettes[cote] + (position - lues[cote]) * CRAN
                raquettes[cote] = max(GAUCHE, min(DROITE, nouvelle))
            lues[cote] = position
        x += vx * duree
        y += vy * duree
        renvoyee = False
        cote = 1 if vy > 0 else -1  # la raquette vers laquelle va la balle
        atteinte = y + R >= BAS if cote == 1 else y - R <= HAUT + EPAISSEUR
        if atteinte and not manquee:
            ecart = x - (raquettes[cote] + LARGEUR / 2)  # du milieu de la raquette à la balle
            if abs(ecart) <= LARGEUR / 2 + R:
                y = BAS - R - 1 if cote == 1 else HAUT + EPAISSEUR + R + 1
                vitesse = min(vitesse * 1.08, 3 * VITESSE)  # la balle accélère
                angle = 2 * ecart / LARGEUR
                vx, vy = vitesse * sin(angle), -cote * vitesse * cos(angle)
                renvoyee = True
            else:
                manquee = True
        distance = sqrt((x - CENTRE) ** 2 + (y - CENTRE) ** 2)
        if distance > LIMITE and not manquee:
            x, y, vx, vy = rebondir(x, y, vx, vy)

        # Dessiner, puis envoyer seulement les lignes qui ont changé.
        bas = max(haut, int(y) - R) + 2 * R
        haut = min(haut, int(y) - R)
        if haut < Y_SCORE + H_SCORE and bas >= Y_SCORE:
            ecrire_scores(jaune, vert)  # la balle a pu passer dessus
        for cote in (1, -1):
            ecran.rect(
                raquettes[cote], lignes[cote], LARGEUR, EPAISSEUR, couleurs[cote], fill=True
            )
        ecran.circle(int(x), int(y), R, WHITE, fill=True)
        ecran.show_rows(haut, bas - haut + 1)
        ecran.show_rows(BAS, EPAISSEUR)
        ecran.show_rows(HAUT, EPAISSEUR)
        if distance > RAYON + R:  # manquée, la balle est sortie de l'écran
            return 1 if vy > 0 else -1
        if renvoyee:
            tone(880, 30)
        sleep_ms(5)


modules = choisir_modules()

while True:
    jaune = vert = 0
    sens = 1
    while jaune < GAGNE and vert < GAGNE:
        sens = jouer_balle(jaune, vert, sens)  # la balle suivante va vers celui qui a manqué
        if sens == 1:
            vert += 1
        else:
            jaune += 1
        tone(150, 400)
        sleep_ms(800)
    ecran.clear()
    gagnant, couleur = ('Jaune', YELLOW) if jaune > vert else ('Vert', GREEN)
    ecran.title(gagnant, color=couleur)
    ecran.value('{}-{}'.format(max(jaune, vert), min(jaune, vert)), color=couleur)
    ecran.subtitle('gagne !', 'A : rejouer')
    ecran.show()
    boutons.was_pressed('A')  # oublier un appui fait pendant la partie
    while not boutons.was_pressed('A'):
        sleep_ms(50)
