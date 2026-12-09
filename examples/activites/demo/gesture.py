"""Sous-menu GESTES : affiche le geste de la main vu par l'APDS-9960 ; MENU revient au menu.

Sur une V1c, l'APDS-9960 est absent : `begin()` renvoie False, l'écran affiche « Pas de capteur »
et le sous-menu attend MENU, comme le croquis Arduino.
"""

from time import sleep_ms

from pins import afficher_ligne, boutons, ecran
from steami import Gesture
from steami_screen import WHITE

geste = Gesture()


def afficher_geste(texte):
    ecran.clear()
    ecran.title('GESTES', WHITE)
    afficher_ligne(texte, 50)
    afficher_ligne('MENU : retour', 90)
    ecran.show()


async def menu_gestes():
    print('--- GESTES ---')

    # L'APDS-9960 n'est que sur V1a et V1b : sur une V1c, begin() renvoie False.
    if not geste.begin():
        print('Pas de capteur de gestes :', geste.error())
        afficher_geste('Pas de capteur')
        while not boutons.was_pressed('MENU'):
            sleep_ms(10)
        return

    afficher_geste('Passer la main')
    while not boutons.was_pressed('MENU'):
        direction = geste.read(200)
        if direction != Gesture.NONE:
            nom = Gesture.name(direction)
            print('Geste :', nom)
            afficher_geste(nom)
