"""Communication : Pong Jacdac.

Un Pong à un joueur sur tout l'écran rond, avec le curseur comme manette : il déplace la raquette
en bas du terrain. La balle rebondit sur le bord du disque ; chaque renvoi rapporte un point et
accélère la balle. L'endroit où elle touche la raquette choisit sa direction : au milieu elle
repart droit, près d'un bout elle part de côté. Une balle manquée coûte une vie : les vies
restantes sont les LED rouges de l'anneau. Après la troisième, un appui sur le bouton carré
relance une partie.

Envoyer une image complète à l'écran de la V1c prend 74 ms environ. Pour aller plus vite, le
programme n'envoie (`show_rows()`) que les lignes où quelque chose bouge. La vitesse de la balle
se compte en pixels par seconde : elle ne dépend pas du nombre d'images.

Matériel : les modules Slider, RGB Ring et Keycap Button du kit Jacdac A de KittenBot, branchés
sur le connecteur Jacdac de la carte.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.82.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint l'anneau ; Ctrl-] quitte mpremote.
"""

from math import cos, sin, sqrt
from random import randrange
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Screen, tone
from steami_screen import BLACK, DARK, WHITE, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, RgbRing, Slider  # noqa: E402

N = 8  # LED de l'anneau du kit A
CENTRE = ecran.width // 2
RAYON = CENTRE - 1  # le terrain : tout le disque
R = max(2, ecran.width // 60)  # rayon de la balle
LIMITE = RAYON - R - 2  # la balle rebondit quand elle est à cette distance du centre
LARGEUR = ecran.width // 5  # la raquette
EPAISSEUR = max(3, ecran.width // 60)
LIGNE = CENTRE + RAYON * 7 // 10  # le haut de la raquette
DEMI = int(sqrt(RAYON**2 - (LIGNE + EPAISSEUR - CENTRE) ** 2)) - 2  # du centre au bord, là
VITESSE = ecran.width * 0.6  # au départ, en pixels par seconde
Y_SCORE = CENTRE // 4
H_SCORE = ecran.text_height()

curseur = Slider()
anneau = RgbRing()
bouton = KeycapButton()


def montrer_vies(vies):
    for i in range(N):
        anneau.set_pixel(i, (255, 0, 0) if i < vies else (0, 0, 0))
    anneau.show()


def lire_raquette(avant):
    position = curseur.position()
    if position != position:  # nan : le curseur est débranché, la raquette attend
        return avant
    return CENTRE - DEMI + int(position * (2 * DEMI - LARGEUR) / 100)


def ecrire_score(score):
    texte = str(score)
    largeur = ecran.text_width(texte)
    ecran.rect(CENTRE - largeur, Y_SCORE, 2 * largeur, H_SCORE, BLACK, fill=True)
    ecran.text(texte, (CENTRE - largeur // 2, Y_SCORE), WHITE)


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
    if abs(vy) < vitesse / 4:  # presque à plat, elle ne reviendrait pas vers la raquette
        vy = vitesse / 4 if vy > 0 else -vitesse / 4
    return CENTRE + nx * LIMITE, CENTRE + ny * LIMITE, vx, vy


def jouer_balle(score):
    """Joue une balle jusqu'à ce qu'elle soit manquée, et rend le score."""
    ecran.clear()
    ecran.circle(CENTRE, CENTRE, RAYON, DARK)
    ecrire_score(score)
    ecran.show()
    raquette = CENTRE - LARGEUR // 2
    x, y = CENTRE, CENTRE - RAYON // 2  # la balle part du haut
    vitesse = VITESSE
    vx, vy = vitesse * randrange(-25, 26) / 100, vitesse * 0.85  # presque droit vers la raquette
    manquee = False
    avant = ticks_ms()
    while True:
        # Effacer ce qui va bouger.
        haut = int(y) - R
        ecran.circle(int(x), int(y), R, BLACK, fill=True)
        ecran.rect(raquette, LIGNE, LARGEUR, EPAISSEUR, BLACK, fill=True)

        # Avancer du temps écoulé, en secondes.
        maintenant = ticks_ms()
        duree = min(ticks_diff(maintenant, avant), 100) / 1000
        avant = maintenant
        raquette = lire_raquette(raquette)
        x += vx * duree
        y += vy * duree
        renvoyee = False
        if not manquee and vy > 0 and y + R >= LIGNE:
            ecart = x - (raquette + LARGEUR / 2)  # du milieu de la raquette à la balle
            if abs(ecart) <= LARGEUR / 2 + R:
                y = LIGNE - R - 1
                vitesse = min(vitesse * 1.08, 3 * VITESSE)  # la balle accélère
                angle = 2 * ecart / LARGEUR
                vx, vy = vitesse * sin(angle), -vitesse * cos(angle)
                renvoyee = True
            else:
                manquee = True
        distance = sqrt((x - CENTRE) ** 2 + (y - CENTRE) ** 2)
        if distance > LIMITE and not manquee:
            x, y, vx, vy = rebondir(x, y, vx, vy)

        # Dessiner, puis envoyer seulement les lignes qui ont changé.
        if renvoyee:
            score += 1
        bas = max(haut, int(y) - R) + 2 * R
        haut = min(haut, int(y) - R)
        if renvoyee or (haut < Y_SCORE + H_SCORE and bas >= Y_SCORE):
            ecrire_score(score)
            ecran.show_rows(Y_SCORE, H_SCORE)
        ecran.rect(raquette, LIGNE, LARGEUR, EPAISSEUR, YELLOW, fill=True)
        ecran.circle(int(x), int(y), R, WHITE, fill=True)
        ecran.show_rows(haut, bas - haut + 1)
        ecran.show_rows(LIGNE, EPAISSEUR)
        if distance > RAYON + R:  # manquée, la balle est sortie de l'écran
            return score
        if renvoyee:
            tone(880, 30)
        sleep_ms(5)


try:
    while True:
        score = 0
        vies = 3
        while vies > 0:
            montrer_vies(vies)
            score = jouer_balle(score)
            vies -= 1
            tone(150, 400)
            sleep_ms(800)
        montrer_vies(0)
        ecran.clear()
        ecran.value(score, label='Perdu ! Score')
        ecran.subtitle('Bouton : rejouer')
        ecran.show()
        bouton.was_pressed()
        while not bouton.was_pressed():
            sleep_ms(50)
finally:
    anneau.clear()
