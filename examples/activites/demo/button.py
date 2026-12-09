"""Sous-menu BOUTONS : affiche le bouton appuyé ; MENU revient au menu.

Comme le croquis Arduino : l'original affichait « MENU » puis revenait aussitôt au menu,
si bien que « MENU » ne se voyait pas ; il reste ici affiché une demi-seconde.
"""

import asyncio

from pins import attendre_bouton, ecran
from steami_screen import WHITE


def afficher_appui(bouton):
    ecran.clear()
    ecran.title('BOUTONS', WHITE)
    ecran.text(bouton, 'CENTER', WHITE)
    ecran.show()


async def menu_boutons():
    ecran.clear()
    ecran.title('BOUTONS', WHITE)
    ecran.show()

    print('--- BOUTONS ---')

    while True:
        bouton = await attendre_bouton()
        if bouton == 'A':
            print('Bouton A appuyé')
            afficher_appui('A')
        elif bouton == 'B':
            print('Bouton B appuyé')
            afficher_appui('B')
        elif bouton == 'MENU':
            print('Bouton MENU appuyé')
            afficher_appui('MENU')
            await asyncio.sleep_ms(500)
            break
