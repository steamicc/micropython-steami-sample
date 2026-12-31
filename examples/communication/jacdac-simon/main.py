"""Communication : Simon Jacdac.

Le jeu de mémoire Simon sur l'anneau de LED, coupé en quatre quarts : rouge, vert, bleu et
jaune, chacun avec sa note. La carte joue une séquence de couleurs, puis c'est au joueur de la
rejouer : tourner le bouton rotatif allume le quart choisi, appuyer sur la molette le valide.
Chaque manche réussie ajoute une couleur à la séquence. L'écran affiche la manche et à qui c'est
le tour. Une erreur termine la partie ; un appui en relance une.

Matériel : les modules Rotary Button et RGB Ring du kit Jacdac A de KittenBot, branchés sur le
connecteur Jacdac de la carte. Un quart de tour de molette (5 crans) passe au quart suivant.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint l'anneau ; Ctrl-] quitte mpremote.
"""

import random
from time import sleep_ms

from steami import Screen, tone
from steami_screen import LIGHT, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import RgbRing, RotaryButton  # noqa: E402

N = 8  # LED de l'anneau du kit A : 2 LED par quart
COULEURS = ((255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 200, 0))
NOTES = (330, 392, 523, 659)  # mi, sol, do, mi

molette = RotaryButton()
anneau = RgbRing()


def attendre(module, nom):
    """Si le module est absent, demande de le brancher ; rend True s'il a fallu attendre."""
    if module.is_connected():
        return False
    ecran.clear()
    ecran.title('SIMON')
    ecran.subtitle('Brancher :', nom, color=WHITE)
    ecran.show()
    while not module.is_connected():
        sleep_ms(200)
    return True


def allumer(quart):
    """Le quart choisi en plein, les autres à peine allumés (None : tous à peine)."""
    for i in range(N):
        q = i * 4 // N
        r, v, b = COULEURS[q]
        if q != quart:
            r, v, b = r // 12, v // 12, b // 12
        anneau.set_pixel(i, (r, v, b))
    anneau.show()


def afficher(manche, message):
    ecran.clear()
    ecran.title('SIMON')
    ecran.value(manche, label='Manche', color=WHITE)
    ecran.subtitle(message, color=LIGHT)
    ecran.show()


def choix_du_joueur(manche):
    """Attend un appui sur la molette et rend le quart choisi."""
    quart = 0
    while not molette.was_pressed():
        if attendre(molette, 'Bouton rotatif'):
            afficher(manche, 'À toi')
        crans = molette.position()
        if crans == crans:  # nan : pas de réponse, on garde le quart
            quart = int(crans) // 5 % 4
        allumer(quart)
        sleep_ms(30)
    return quart


attendre(molette, 'Bouton rotatif')
attendre(anneau, 'Anneau de LED')
try:
    while True:
        sequence = []
        perdu = False
        while not perdu:
            sequence.append(random.randrange(4))
            afficher(len(sequence), 'Regarde')
            sleep_ms(600)
            for quart in sequence:
                allumer(quart)
                tone(NOTES[quart], 300)
                sleep_ms(400)
                allumer(None)
                sleep_ms(150)
            afficher(len(sequence), 'À toi')
            molette.was_pressed()  # oublie un appui fait pendant la séquence
            for attendu in sequence:
                quart = choix_du_joueur(len(sequence))
                tone(NOTES[quart], 200)
                if quart != attendu:
                    perdu = True
                    break
            sleep_ms(500)
        anneau.fill((255, 0, 0))
        tone(150, 600)
        afficher(len(sequence) - 1, 'Perdu ! Appuyer')
        while not molette.was_pressed():
            if attendre(molette, 'Bouton rotatif'):
                afficher(len(sequence) - 1, 'Perdu ! Appuyer')
            sleep_ms(50)
finally:
    anneau.clear()
