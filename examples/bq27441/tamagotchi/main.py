"""Jauge de batterie : le Tamagotchi de la batterie.

Une créature vieillit avec la vraie charge de la batterie et demande, de temps en temps, à
manger ou à jouer. Chaque manche : la créature attend une seconde, puis dit ce qu'il lui faut
(`Je m'ennuie` ou `J'ai faim`) avec un sprite triste ou affamé et un son. Choisir la réponse dans
le menu avec le D-PAD en moins de 5 secondes : la bonne (`jouer` quand elle s'ennuie, `manger`
quand elle a faim) montre un sprite content et joue le son de réussite ; une mauvaise réponse, ou
aucune, montre un sprite en colère et joue le son d'échec.

La créature a trois stades de croissance : batterie à 70 % ou plus, de 40 % à moins de 70 %, sous
40 %. Elle grandit à mesure que la batterie se vide. Au début d'une manche, la mélodie d'évolution
joue à chaque changement de stade, aussi quand il redescend parce que la batterie se charge.
Quand la batterie tombe sous 10 %, la mélodie d'évolution joue une dernière fois et la partie est
finie (`Fin de partie`).

Commandes :
    UP / DOWN  -> se déplacer dans le menu d'actions
    LEFT       -> valider la sélection

Matériel : la jauge BQ27441 et l'expandeur du D-PAD (MCP23009E), sur le bus I2C interne de toutes
les révisions, l'écran et le buzzer de la carte. La jauge ne répond qu'avec une batterie branchée.
Aucun montage. Si le D-PAD ne répond pas, le programme l'écrit et s'arrête.

L'écran est `steami.Screen` : le SSD1327 128x128 sur V1a et V1b, le GC9A01 rond 240x240 sur V1c.
La disposition est donnée en unités de 128 px et mise à l'échelle avec `ecran.u()`. `Buttons` lit
le D-PAD de la couche steami, `tone()` et `no_tone()` pilotent le buzzer.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import choice
from time import sleep_ms, ticks_diff, ticks_ms

import micropython
from bq27441 import BQ27441
from steami import Buttons, Screen, Steami, no_tone, tone
from steami_screen import WHITE

# --- Matériel ---

ecran = Screen()
ecran.begin()  # réserve l'image en mémoire, au début du programme

boutons = Buttons()
if not boutons.begin():
    print('D-PAD absent :', boutons.error())  # un SystemExit n'afficherait rien
    raise SystemExit

jauge = BQ27441(Steami.i2c())

# --- Constantes ---

NOMS = ('UP', 'DOWN', 'LEFT', 'RIGHT')

ACTIONS = ['manger', 'jouer']
BESOINS = ["Je m'ennuie", "J'ai faim"]

DUREE_REPOS_MS = 1000
DELAI_REPONSE_MS = 5000
DUREE_RESULTAT_MS = 1000

# Lignes, en unités de 128 px (mises à l'échelle avec ecran.u)
Y_CHARGE = 10
Y_BESOIN = 20
Y_SPRITE = 64  # centre de la créature
Y_MENU = 100
ECART_MENU = 14

# --- Sprites ---

SPRITE_BASE = [
    [0, 0, 15, 15, 0, 0, 0, 0, 0, 15, 15, 0, 0],
    [0, 15, 15, 15, 15, 0, 0, 0, 15, 15, 15, 15, 0],
    [0, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 0],
    [0, 15, 15, 0, 0, 0, 0, 0, 0, 0, 15, 15, 0],
    [0, 15, 0, 0, 15, 0, 0, 0, 15, 0, 0, 15, 0],
    [15, 0, 0, 0, 0, 15, 15, 15, 0, 0, 0, 0, 15],
    [15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15],
    [0, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15, 0],
    [15, 0, 0, 15, 0, 0, 0, 0, 0, 15, 0, 15, 0],
    [0, 15, 15, 0, 0, 0, 0, 0, 0, 15, 15, 15, 0],
    [0, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15, 0],
    [0, 0, 15, 0, 0, 0, 0, 0, 0, 0, 15, 0, 0],
    [0, 0, 0, 15, 0, 15, 15, 15, 0, 15, 0, 0, 0],
    [0, 0, 0, 15, 0, 15, 0, 15, 0, 15, 0, 0, 0],
    [0, 0, 0, 0, 15, 0, 0, 0, 15, 0, 0, 0, 0],
]

SPRITE_HUNGRY = [
    [0, 0, 15, 15, 0, 0, 0, 0, 0, 15, 15, 0, 0],
    [0, 15, 15, 15, 15, 0, 0, 0, 15, 15, 15, 15, 0],
    [0, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 0],
    [0, 15, 15, 0, 0, 0, 0, 0, 0, 0, 15, 15, 0],
    [0, 15, 0, 0, 15, 0, 0, 0, 15, 0, 0, 15, 0],
    [15, 0, 0, 0, 0, 15, 15, 15, 0, 0, 0, 0, 15],
    [15, 0, 0, 0, 0, 15, 15, 15, 0, 0, 0, 0, 15],
    [0, 15, 0, 0, 0, 15, 15, 15, 0, 0, 0, 15, 0],
    [15, 0, 0, 15, 0, 0, 0, 0, 0, 15, 0, 15, 0],
    [0, 15, 15, 0, 0, 0, 0, 0, 0, 15, 15, 15, 0],
    [0, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15, 0],
    [0, 0, 15, 0, 0, 0, 0, 0, 0, 0, 15, 0, 0],
    [0, 0, 0, 15, 0, 15, 15, 15, 0, 15, 0, 0, 0],
    [0, 0, 0, 15, 0, 15, 0, 15, 0, 15, 0, 0, 0],
    [0, 0, 0, 0, 15, 0, 0, 0, 15, 0, 0, 0, 0],
]

SPRITE_SAD = [
    [0, 0, 15, 15, 0, 0, 0, 0, 0, 15, 15, 0, 0],
    [0, 15, 15, 15, 15, 0, 0, 0, 15, 15, 15, 15, 0],
    [0, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 0],
    [0, 15, 15, 0, 0, 0, 0, 0, 0, 0, 15, 15, 0],
    [0, 15, 0, 15, 15, 0, 0, 0, 15, 15, 0, 15, 0],
    [15, 0, 0, 0, 0, 0, 15, 0, 0, 0, 0, 0, 15],
    [15, 0, 0, 0, 0, 15, 0, 15, 0, 0, 0, 0, 15],
    [0, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15, 0],
    [15, 0, 0, 15, 0, 0, 0, 0, 0, 15, 0, 15, 0],
    [0, 15, 15, 0, 0, 0, 0, 0, 0, 15, 15, 15, 0],
    [0, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15, 0],
    [0, 0, 15, 0, 0, 0, 0, 0, 0, 0, 15, 0, 0],
    [0, 0, 0, 15, 0, 15, 15, 15, 0, 15, 0, 0, 0],
    [0, 0, 0, 15, 0, 15, 0, 15, 0, 15, 0, 0, 0],
    [0, 0, 0, 0, 15, 0, 0, 0, 15, 0, 0, 0, 0],
]

SPRITE_HAPPY = [
    [0, 0, 15, 15, 0, 0, 0, 0, 0, 15, 15, 0, 0],
    [0, 15, 15, 15, 15, 0, 0, 0, 15, 15, 15, 15, 0],
    [0, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 0],
    [0, 15, 15, 0, 0, 0, 0, 0, 0, 0, 15, 15, 0],
    [0, 15, 0, 0, 15, 0, 0, 0, 15, 0, 0, 15, 0],
    [15, 0, 0, 15, 0, 15, 0, 15, 0, 15, 0, 0, 15],
    [15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15],
    [0, 15, 0, 0, 0, 15, 15, 15, 0, 0, 0, 15, 0],
    [15, 0, 0, 15, 0, 0, 0, 0, 0, 15, 0, 15, 0],
    [0, 15, 15, 0, 0, 0, 0, 0, 0, 15, 15, 15, 0],
    [0, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15, 0],
    [0, 0, 15, 0, 0, 0, 0, 0, 0, 0, 15, 0, 0],
    [0, 0, 0, 15, 0, 15, 15, 15, 0, 15, 0, 0, 0],
    [0, 0, 0, 15, 0, 15, 0, 15, 0, 15, 0, 0, 0],
    [0, 0, 0, 0, 15, 0, 0, 0, 15, 0, 0, 0, 0],
]

SPRITE_ANGRY = [
    [0, 0, 15, 15, 0, 0, 0, 0, 0, 15, 15, 0, 0],
    [0, 15, 15, 15, 15, 0, 0, 0, 15, 15, 15, 15, 0],
    [0, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 0],
    [0, 15, 15, 0, 0, 0, 0, 0, 0, 0, 15, 15, 0],
    [0, 15, 0, 15, 0, 0, 0, 0, 0, 15, 0, 15, 0],
    [15, 0, 0, 0, 15, 0, 0, 0, 15, 0, 0, 0, 15],
    [15, 0, 0, 0, 0, 0, 15, 0, 0, 0, 0, 0, 15],
    [0, 15, 0, 0, 0, 15, 0, 15, 0, 0, 0, 15, 0],
    [15, 0, 0, 15, 0, 0, 0, 0, 0, 15, 0, 15, 0],
    [0, 15, 15, 0, 0, 0, 0, 0, 0, 15, 15, 15, 0],
    [0, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15, 0],
    [0, 0, 15, 0, 0, 0, 0, 0, 0, 0, 15, 0, 0],
    [0, 0, 0, 15, 0, 15, 15, 15, 0, 15, 0, 0, 0],
    [0, 0, 0, 15, 0, 15, 0, 15, 0, 15, 0, 0, 0],
    [0, 0, 0, 0, 15, 0, 0, 0, 15, 0, 0, 0, 0],
]

SPRITE_DEAD = [
    [0, 0, 0, 0, 0, 0, 15, 15, 15, 15, 15, 15, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 15, 15, 0, 0, 0, 0, 0, 0, 15, 15, 0, 0, 0],
    [0, 0, 0, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15, 0, 0],
    [0, 0, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15, 0],
    [0, 0, 15, 0, 0, 0, 0, 0, 0, 0, 0, 15, 0, 15, 0, 15, 0],
    [0, 15, 0, 0, 15, 15, 0, 0, 0, 0, 0, 15, 0, 15, 0, 0, 15],
    [0, 15, 0, 15, 0, 0, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15],
    [0, 15, 0, 15, 0, 0, 0, 0, 0, 0, 15, 0, 15, 0, 15, 0, 15],
    [15, 0, 0, 0, 15, 0, 0, 0, 0, 0, 15, 15, 15, 15, 15, 0, 15],
    [15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15, 15, 15, 15, 15, 0, 15],
    [15, 0, 0, 0, 0, 0, 0, 0, 0, 15, 15, 15, 15, 15, 0, 15, 0],
    [0, 15, 0, 0, 0, 0, 0, 0, 0, 15, 0, 15, 0, 15, 0, 15, 0],
    [0, 0, 15, 15, 15, 0, 0, 0, 0, 0, 0, 0, 0, 0, 15, 0, 0],
    [0, 0, 0, 0, 0, 15, 15, 0, 0, 0, 0, 15, 15, 15, 0, 0, 0],
    [0, 0, 0, 0, 0, 0, 0, 15, 15, 15, 15, 0, 0, 0, 0, 0, 0],
]

# --- Sons ---

SONS = {
    'depart': [
        (523, 120),
        (659, 120),
        (784, 120),
        (1047, 400),
    ],
    'faim': [
        (400, 150),
        (350, 150),
        (300, 300),
    ],
    'ennui': [
        (500, 120),
        (650, 120),
        (800, 200),
    ],
    'reussite': [
        (600, 100),
        (800, 100),
        (1000, 200),
    ],
    'evolution': [
        (600, 120),
        (750, 120),
        (900, 120),
        (1100, 150),
        (1300, 300),
    ],
    'echec': [
        (500, 150),
        (400, 150),
        (300, 400),
    ],
}

# --- Fonctions ---


def attendre_bouton():
    """Lit le D-PAD une fois et rend le nom du bouton appuyé, une fois relâché, ou None."""
    for nom in NOMS:
        if boutons.is_pressed(nom):
            while boutons.is_pressed(nom):
                sleep_ms(20)
            return nom
    return None


@micropython.native
def dessiner_personnage(cy, echelle, sprite):
    """Dessine un sprite en pixel art au centre de l'écran, son centre à la ligne cy.

    Chaque pixel du sprite est un carré de echelle * k px (k = 1 sur 128 px, 2 sur 240 px).
    """
    bloc = echelle * ecran.k
    x0 = ecran.width // 2 - len(sprite[0]) * bloc // 2
    y0 = cy - len(sprite) * bloc // 2
    for y, ligne in enumerate(sprite):
        for x, couleur in enumerate(ligne):
            if couleur:
                ecran.rect(x0 + x * bloc, y0 + y * bloc, bloc, bloc, WHITE, fill=True)


def texte_centre(texte, y):
    """Écrit un texte centré horizontalement, son haut à la ligne y (unités de 128 px)."""
    largeur_car = ecran.width // ecran.max_chars  # 8 px sur 128 et sur 240
    ecran.text(texte, at=(ecran.width // 2 - len(texte) * largeur_car // 2, ecran.u(y)))


def echelle_stade(charge):
    """Rend le stade de croissance de la créature pour une charge : 1, 2 ou 3.

    Le stade est aussi l'échelle du sprite : la créature grandit quand la batterie se vide.
    """
    if charge >= 70:
        return 1
    if charge >= 40:
        return 2
    return 3


def creer_ecran(selection, besoin, sprite, charge):
    """Dessine une image du jeu : sprite, besoin, charge et menu d'actions."""
    ecran.clear()
    texte_centre(besoin, Y_BESOIN)
    texte_centre(str(charge), Y_CHARGE)

    dessiner_personnage(ecran.u(Y_SPRITE), echelle_stade(charge), sprite)

    for indice, libelle in enumerate(ACTIONS):
        y_ligne = Y_MENU + indice * ECART_MENU
        prefixe = '>' if indice == selection else ' '
        texte_centre(prefixe + libelle, y_ligne)

    ecran.show()


def creer_ecran_fin():
    """Affiche l'écran de fin de partie."""
    ecran.clear()
    texte_centre('Fin de partie', Y_BESOIN)
    dessiner_personnage(ecran.u(Y_SPRITE), 3, SPRITE_DEAD)
    ecran.show()


def verifier_action(selection, besoin):
    """Vérifie que l'action choisie répond au besoin du moment."""
    nom = ACTIONS[selection]
    return (besoin == "Je m'ennuie" and nom == 'jouer') or (
        besoin == "J'ai faim" and nom == 'manger'
    )


def jouer_son(nom):
    """Joue une courte mélodie du dictionnaire SONS."""
    for frequence, duree_ms in SONS[nom]:
        tone(frequence)
        sleep_ms(duree_ms)
        no_tone()
        sleep_ms(30)


# --- Boucle principale du jeu ---


def principal():
    """Lance le Tamagotchi."""
    jouer_son('depart')
    en_vie = True
    stade_precedent = echelle_stade(jauge.state_of_charge())

    try:
        while en_vie:
            selection = 0
            charge = jauge.state_of_charge()

            # Évolution : le stade de croissance a changé (il monte quand la batterie se
            # vide, il redescend si elle se charge)
            stade = echelle_stade(charge)
            if stade != stade_precedent:
                jouer_son('evolution')
                stade_precedent = stade

            # Phase de repos
            creer_ecran(selection, ' ', SPRITE_BASE, charge)
            sleep_ms(DUREE_REPOS_MS)

            # Phase du besoin
            besoin = choice(BESOINS)
            if besoin == "Je m'ennuie":
                sprite = SPRITE_SAD
                jouer_son('ennui')
            else:
                sprite = SPRITE_HUNGRY
                jouer_son('faim')

            creer_ecran(selection, besoin, sprite, charge)

            # Phase de réponse
            debut = ticks_ms()
            gagne = None

            while True:
                ecoule = ticks_diff(ticks_ms(), debut)
                if ecoule >= DELAI_REPONSE_MS:
                    break

                bouton = attendre_bouton()
                if bouton == 'UP':
                    selection = (selection - 1) % len(ACTIONS)
                    creer_ecran(selection, besoin, sprite, charge)
                elif bouton == 'DOWN':
                    selection = (selection + 1) % len(ACTIONS)
                    creer_ecran(selection, besoin, sprite, charge)
                elif bouton == 'LEFT':
                    gagne = verifier_action(selection, besoin)
                    break
                sleep_ms(20)

            # Phase du résultat
            if gagne:
                creer_ecran(selection, besoin, SPRITE_HAPPY, charge)
                jouer_son('reussite')
            else:
                creer_ecran(selection, besoin, SPRITE_ANGRY, charge)
                jouer_son('echec')
            sleep_ms(DUREE_RESULTAT_MS)

            if charge < 10:
                en_vie = False
                jouer_son('evolution')
                creer_ecran_fin()
    finally:
        no_tone()


principal()
