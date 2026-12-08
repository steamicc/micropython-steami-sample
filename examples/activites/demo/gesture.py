"""Sous-menu GESTURE : affiche le geste de la main vu par l'APDS-9960 ; MENU revient au menu.

Sur une V1c, l'APDS-9960 est absent : `begin()` renvoie False, l'écran affiche « No sensor »
et le sous-menu attend MENU, comme le croquis Arduino.
"""

from time import sleep_ms

from pins import afficher_ligne, boutons, ecran
from steami import Gesture
from steami_screen import WHITE

geste = Gesture()


def afficher_geste(texte):
    ecran.clear()
    ecran.title('GESTURE', WHITE)
    afficher_ligne(texte, 50)
    afficher_ligne('MENU: back', 90)
    ecran.show()


async def menu_gestes():
    print('--- GESTURE ---')

    # L'APDS-9960 n'est que sur V1a et V1b : sur une V1c, begin() renvoie False.
    if not geste.begin():
        print('No gesture sensor:', geste.error())
        afficher_geste('No sensor')
        while not boutons.was_pressed('MENU'):
            sleep_ms(10)
        return

    afficher_geste('Move a hand')
    while not boutons.was_pressed('MENU'):
        direction = geste.read(200)
        if direction != Gesture.NONE:
            nom = Gesture.name(direction)
            print('Gesture:', nom)
            afficher_geste(nom)
