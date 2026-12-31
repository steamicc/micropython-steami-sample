"""Petit projet : compter les étages montés.

Compte les étages montés à pied, grâce à la pression de l'air : elle baisse d'environ 0,36 hPa quand
on monte de trois mètres. MENU remet à zéro.

- La mesure tremble un peu : chaque nouvelle valeur ne compte que pour un dixième, ce qui la lisse.
- Un étage compte quand on est monté de `ETAGE_M` mètres depuis le point le plus bas. Descendre ne
  retire rien : le point de départ descend avec soi.
- La météo change aussi la pression, mais bien plus lentement que des jambes.

Pour aller plus loin : mesurer la hauteur d'un vrai étage et changer `ETAGE_M`, ou compter aussi les
étages descendus.

Matériel : le capteur de pression, l'écran et le bouton MENU de la carte, sur toutes les révisions. Sur
batterie pour monter avec.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from math import isnan
from time import sleep_ms

from steami import Buttons, Pressure, Screen
from steami_screen import GREEN, YELLOW

ETAGE_M = 2.8
OBJECTIF = 10  # étages
METRES_PAR_HPA = 8.4  # près du niveau de la mer

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
capteur = Pressure()
capteur.begin()


def afficher(etages, metres):
    ecran.clear()
    ecran.gauge(min(etages, OBJECTIF), 0, OBJECTIF, color=GREEN if etages >= OBJECTIF else YELLOW)
    ecran.value(etages, unit='étages')
    if isnan(metres):  # nan : le capteur n'a encore rien mesuré
        ecran.subtitle('Pas de mesure')
    else:
        ecran.subtitle('+' + str(round(metres, 1)) + ' m')
    ecran.show()


pression = capteur.read()
point_bas = pression  # la pression la plus forte : le point le plus bas
etages = 0

while True:
    mesure = capteur.read()
    if isnan(pression):  # pas de mesure au départ : commencer par celle-ci
        pression = point_bas = mesure
    elif not isnan(mesure):  # nan quand le capteur ne répond pas
        # Lisser : neuf dixièmes de l'ancienne valeur, un dixième de la nouvelle
        pression = 0.9 * pression + 0.1 * mesure
    point_bas = max(point_bas, pression)
    metres = (point_bas - pression) * METRES_PAR_HPA
    if metres >= ETAGE_M:
        etages += 1
        point_bas -= ETAGE_M / METRES_PAR_HPA  # l'étage suivant part d'ici
        metres -= ETAGE_M
        print('Étages :', etages)
    if boutons.was_pressed('MENU'):
        etages = 0
        point_bas = pression
        metres = 0.0
    afficher(etages, metres)
    sleep_ms(100)
