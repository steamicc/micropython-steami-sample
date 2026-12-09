"""Sous-menu LED : allume ou éteint la LED rouge, bleue ou verte."""

from pins import afficher_menu, attendre_bouton, boucler, leds
from steami import Led

ELEMENTS = ['ROUGE', 'BLEU', 'VERT', 'QUITTER']
COULEURS = (Led.RED, Led.BLUE, Led.GREEN)


async def menu_led():
    print('--- LED ---')

    index = 0

    while True:
        afficher_menu('LED', ELEMENTS, index)
        print(f'> {ELEMENTS[index]}')

        bouton = await attendre_bouton()
        if bouton == 'A':
            index -= 1
        elif bouton == 'B':
            index += 1
        elif bouton == 'MENU':
            if ELEMENTS[index] == 'QUITTER':
                break
            leds.toggle(COULEURS[index])

        index = boucler(index, len(ELEMENTS))
