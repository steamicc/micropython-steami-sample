"""Sous-menu CAPTEURS : température, humidité, distance et lumière, mises à jour en continu ;
MENU revient au menu.

Sur une V1c, le capteur de lumière (APDS-9960) est absent : « Lum: 0 ».
"""

from time import sleep_ms

from pins import boutons, distance, ecran, humidite, lumiere, temperature
from steami_screen import WHITE


def afficher_capteurs():
    lignes = [
        f'Temp: {round(temperature.read(), 1)} C',
        f'Hum: {round(humidite.read(), 1)} %',
        f'Dist: {distance.read()}mm',
        f'Lum: {lumiere.read()}',
    ]
    # Un seul bloc, aligné à gauche et centré sur la ligne la plus large et sur le centre de
    # l'écran, pour rester dans l'écran rond de la V1c. Cellules de 8 px de large et
    # ecran.text_height() px de haut (8 sur 128 px, 16 sur 240 px) ; une ligne toutes les
    # hauteurs de cellule + 2k px (10 sur 128 px, 20 sur 240 px).
    h = ecran.text_height()
    pas = h + 2 * ecran.k
    x = (ecran.width - max(len(ligne) for ligne in lignes) * 8) // 2
    y = ecran.center[1] - (3 * pas + h) // 2
    ecran.clear()
    ecran.title('CAPTEURS', WHITE)
    for i, ligne in enumerate(lignes):
        ecran.text(ligne, (x, y + i * pas), WHITE)
    ecran.show()


async def menu_capteurs():
    print('--- CAPTEURS ---')

    afficher_capteurs()

    while not boutons.was_pressed('MENU'):
        sleep_ms(100)
        afficher_capteurs()
