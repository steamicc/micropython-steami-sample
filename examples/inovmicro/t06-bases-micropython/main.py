"""Fiche I-Novmicro : découvrir les bases de MicroPython, le jeu de pile ou face.

D'après la fiche Découvrir les bases de MicroPython du wiki du LAB (I-Novmicro #2), CC BY-SA 4.0.

Choisir une couleur : A pour rouge, B pour bleu (les autres boutons sont ignorés). La LED montre ce
choix, puis la carte tire une couleur au hasard et l'allume une seconde. La console écrit « Gagné ! »
si les deux couleurs sont les mêmes, « Perdu ! » sinon, et la partie recommence. Les LED s'éteignent
à l'arrêt (Ctrl-C dans la console).

Matériel : les boutons A et B et la LED de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from random import choice
from time import sleep_ms

from steami import Buttons, Led

COULEURS = ['rouge', 'bleu']
DUREE_CHOIX_MS = 500
DUREE_TIRAGE_MS = 1000
PAUSE_MS = 500

leds = Led()
boutons = Buttons()
boutons.begin()


def lire_choix():
    while True:
        bouton = boutons.wait_for_press()
        if bouton == 'A':
            return 'rouge'
        if bouton == 'B':
            return 'bleu'


def montrer(couleur, duree_ms):
    if couleur == 'rouge':
        leds.on(Led.RED)
    else:
        leds.on(Led.BLUE)
    sleep_ms(duree_ms)
    leds.off()


try:
    while True:
        print('Rouge (A) ou bleu (B) ?')
        choix = lire_choix()
        montrer(choix, DUREE_CHOIX_MS)
        sleep_ms(PAUSE_MS)

        tirage = choice(COULEURS)
        montrer(tirage, DUREE_TIRAGE_MS)
        if choix == tirage:
            print('Gagné !')
        else:
            print('Perdu !')
        sleep_ms(PAUSE_MS)
finally:
    leds.off()
