"""Communication : Pong circulaire Jacdac.

Un Pong pour deux où les raquettes sont des arcs qui tournent au bord de l'écran rond, un vert et
un jaune. Il est fait pour deux boutons rotatifs, un par joueur : ils tournent sans fin, comme les
arcs. Avec un seul bouton rotatif, le joueur jaune prend le curseur : d'un bout à l'autre, il fait
faire un tour complet à son arc.

Chacun renvoie la balle à son tour : elle a la couleur de celui qui doit la renvoyer. Si elle sort
de l'écran, l'autre joueur gagne un point ; le premier à 5 gagne. Les deux arcs arrêtent la balle :
celui qui vient de jouer a intérêt à s'écarter, car s'il la renvoie encore, elle garde sa couleur
et sauve son adversaire mal placé. Chaque renvoi accélère la balle. Un appui sur un bouton rotatif
relance une partie.

Les deux boutons sont pareils : au démarrage, le programme demande à chaque joueur de tourner le
sien. `choose()` l'attache à son arc, quel que soit l'ordre des modules sur le câble.

Envoyer une image complète à l'écran de la V1c prend 74 ms environ. Pour aller plus vite, le
programme n'envoie (`show_rows()`) que les lignes où quelque chose bouge. La vitesse de la balle
se compte en pixels par seconde : elle ne dépend pas du nombre d'images. Un arc est
une suite de petits carrés dont les places sont calculées une fois au départ : le programme ne
redessine que ceux qui changent, c'est plus court que de tracer tout l'arc à chaque image.

Matériel : deux modules Rotary Button de KittenBot (conseillé), ou un Rotary Button et un Slider,
branchés sur le connecteur Jacdac de la carte.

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

from steami import Screen, tone
from steami_screen import BLACK, GREEN, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import RotaryButton, Slider, get_bus  # noqa: E402

get_bus()  # le bus Jacdac aussi demande un bloc de 4 Ko : avant de calculer les cases

GAGNE = 5  # points pour gagner
VERT, JAUNE = 0, 1
NOMS = ('Vert', 'Jaune')
COULEURS = (GREEN, YELLOW)
CASES = 120  # le tour de l'écran est coupé en 120 cases, de 3 degrés
LONGUEUR = 20  # cases d'un arc : 60 degrés
CRAN = 4  # cases par cran du bouton rotatif
CENTRE = ecran.width // 2
COTE = max(3, ecran.width // 40)  # côté du carré d'une case, en pixels
R = max(2, ecran.width // 60)  # rayon de la balle
# Deux anneaux voisins, le vert dehors : les arcs se croisent sans se cacher.
RAYONS = (CENTRE - COTE, CENTRE - COTE * 5 // 2)
# La balle touche l'arc d'un joueur quand elle est à cette distance du centre.
LIMITES = (RAYONS[VERT] - COTE - R, RAYONS[JAUNE] - COTE - R)
VITESSE = ecran.width * 0.35  # au départ, en pixels par seconde
H_SCORE = ecran.text_height()
Y_SCORE = CENTRE - H_SCORE // 2

TOURNER = 0x10FA29C9  # le service Jacdac d'un bouton qui tourne


def places(rayon):
    """Le coin de chaque case d'un anneau, à partir du haut, dans le sens d'une montre."""
    coins = []
    for case in range(CASES):
        angle = radians(case * 360 / CASES)
        x = CENTRE + rayon * sin(angle) - COTE / 2
        y = CENTRE - rayon * cos(angle) - COTE / 2
        coins.append((int(x + 0.5), int(y + 0.5)))
    return coins


ANNEAUX = (places(RAYONS[VERT]), places(RAYONS[JAUNE]))


def cases_arc(milieu):
    return [(milieu - LONGUEUR // 2 + i) % CASES for i in range(LONGUEUR + 1)]


def colorier(joueur, cases, couleur):
    for case in cases:
        x, y = ANNEAUX[joueur][case]
        ecran.rect(x, y, COTE, COTE, couleur, fill=True)


def envoyer(joueur, cases):
    """Envoie à l'écran les lignes de ces cases."""
    if cases:
        hauts = [ANNEAUX[joueur][case][1] for case in cases]
        ecran.show_rows(min(hauts), max(hauts) - min(hauts) + COTE)


def deplacer(joueur, avant, apres):
    """Déplace un arc : efface les cases quittées, colorie les autres, n'envoie que ce qui change."""
    anciennes, nouvelles = cases_arc(avant), cases_arc(apres)
    quittees = [case for case in anciennes if case not in nouvelles]
    colorier(joueur, quittees, BLACK)
    colorier(joueur, nouvelles, COULEURS[joueur])
    envoyer(joueur, quittees)
    envoyer(joueur, [case for case in nouvelles if case not in anciennes])


def couvre(milieu, x, y):
    """L'arc qui a ce milieu est-il devant la balle ?"""
    angle = degrees(atan2(x - CENTRE, CENTRE - y))  # 0 en haut, dans le sens d'une montre
    # L'écart entre la balle et le milieu de l'arc, de 0 à la moitié du tour.
    ecart = abs((angle * CASES / 360 - milieu + CASES / 2) % CASES - CASES / 2)
    return ecart <= LONGUEUR / 2 + 1


def consigne(joueur):
    ecran.clear()
    ecran.title('PONG ROND')
    ecran.value(NOMS[joueur], color=COULEURS[joueur])
    ecran.subtitle('Tourner', 'son bouton')
    ecran.show()
    return 'Joueur {} : tourner son bouton'.format(NOMS[joueur].lower())


def choisir_modules():
    """Le module de chaque joueur : deux boutons rotatifs, ou un seul et le curseur."""
    vert = RotaryButton.choose(consigne(VERT))
    rotatifs = [appareil for appareil in get_bus().devices() if TOURNER in appareil.services]
    if len(rotatifs) > 1:
        return vert, RotaryButton.choose(consigne(JAUNE))
    return vert, Slider()


def ecrire_scores(scores):
    for joueur, x in ((VERT, CENTRE * 2 // 3), (JAUNE, CENTRE * 4 // 3)):
        texte = str(scores[joueur])
        ecran.text(texte, (x - ecran.text_width(texte) // 2, Y_SCORE), COULEURS[joueur])


def jouer_balle(scores, joueur):
    """Joue une balle, que joueur doit renvoyer en premier ; rend celui qui l'a manquée."""
    arcs = [CASES * 3 // 4, CASES // 4]  # la case du milieu de chaque arc
    lues = [module.position() for module in modules]
    ecran.clear()
    ecrire_scores(scores)
    for j in (VERT, JAUNE):
        colorier(j, cases_arc(arcs[j]), COULEURS[j])
    ecran.show()
    x = y = CENTRE
    vitesse = VITESSE
    direction = radians(randrange(360))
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

        # Les raquettes : la nouvelle place de chaque arc.
        nouveaux = arcs[:]
        for j in (VERT, JAUNE):
            position = modules[j].position()
            if position != position:  # nan : le module est débranché, l'arc attend
                continue
            if isinstance(modules[j], Slider):
                nouveaux[j] = int(position * CASES / 100) % CASES
            elif lues[j] == lues[j]:
                nouveaux[j] = (arcs[j] + (position - lues[j]) * CRAN) % CASES
            lues[j] = position

        # La balle arrive au bord : elle rencontre l'anneau jaune, puis le vert.
        distance = sqrt((x - CENTRE) ** 2 + (y - CENTRE) ** 2)
        renvoyee = False
        for j in (JAUNE, VERT):
            passe = ancienne < LIMITES[j] <= distance
            if passe and not renvoyee and couvre(nouveaux[j], x, y):
                if j != joueur and couvre(nouveaux[joueur], x, y):
                    j = joueur  # les deux arcs sont là : la balle est à celui qui l'attendait
                angle = atan2(x - CENTRE, CENTRE - y)
                x, y = CENTRE + LIMITES[j] * sin(angle), CENTRE - LIMITES[j] * cos(angle)
                vitesse = min(vitesse * 1.06, 3 * VITESSE)
                # Elle repart vers le centre, un peu de côté : l'autre joueur doit bouger.
                direction = angle + radians(180 + randrange(-50, 51))
                vx, vy = vitesse * sin(direction), -vitesse * cos(direction)
                joueur = 1 - j  # au tour de celui qui n'a pas touché la balle
                distance = LIMITES[j]
                renvoyee = True

        for j in (VERT, JAUNE):
            if nouveaux[j] != arcs[j]:
                deplacer(j, arcs[j], nouveaux[j])
        arcs = nouveaux

        if max(ancienne, distance) >= LIMITES[JAUNE]:  # la balle a pu passer sur les arcs
            for j in (VERT, JAUNE):
                colorier(j, cases_arc(arcs[j]), COULEURS[j])
        ancienne = distance

        # La balle, et les lignes où elle était et où elle est.
        bas = max(haut, int(y) - R) + 2 * R
        haut = min(haut, int(y) - R)
        if haut < Y_SCORE + H_SCORE and bas >= Y_SCORE:
            ecrire_scores(scores)  # la balle a pu passer dessus
        ecran.circle(int(x), int(y), R, COULEURS[joueur], fill=True)
        ecran.show_rows(haut, bas - haut + 1)
        if distance > CENTRE + R:  # la balle est sortie de l'écran
            return joueur
        if renvoyee:
            tone(880 if joueur == VERT else 660, 30)
        sleep_ms(5)


modules = choisir_modules()
boutons = [module for module in modules if isinstance(module, RotaryButton)]

while True:
    scores = [0, 0]
    joueur = VERT
    while max(scores) < GAGNE:
        joueur = jouer_balle(scores, joueur)  # celui qui a manqué commence la balle suivante
        scores[1 - joueur] += 1
        tone(150, 400)
        sleep_ms(800)
    gagnant = 1 - joueur
    ecran.clear()
    ecran.title(NOMS[gagnant], color=COULEURS[gagnant])
    ecran.value('{}-{}'.format(scores[gagnant], scores[joueur]), color=COULEURS[gagnant])
    ecran.subtitle('gagne !', 'Appui : rejouer')
    ecran.show()
    for bouton in boutons:
        bouton.was_pressed()  # oublier les appuis faits pendant la partie
    while not any([bouton.was_pressed() for bouton in boutons]):
        sleep_ms(50)
