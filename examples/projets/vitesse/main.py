"""Petit projet : mesurer une vitesse sans contact.

Poser la carte écran vers le haut et approcher la main, ou laisser descendre un objet tenu au-dessus.
Le capteur de distance chronomètre le passage entre deux lignes invisibles, à 60 cm puis à 20 cm.
La vitesse est la distance entre les lignes divisée par le temps.

Reculer au-delà de 60 cm avant de recommencer. Le capteur ne fait que cinq mesures par
seconde : la vitesse est approchée, et un passage trop rapide est refusé.

Pour aller plus loin : comparer une feuille à plat et une boule de papier tenues à la même hauteur,
ou convertir en km/h (multiplier par 3,6).

Matériel : le capteur de distance et l'écran de la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_us

from steami import Distance, Screen
from steami_screen import GREEN

LIGNE_LOIN = 600  # mm
LIGNE_PRES = 200  # mm
LONGUEUR_M = (LIGNE_LOIN - LIGNE_PRES) / 1000
DUREE_MIN_S = 0.35  # moins de deux mesures : le capteur en fait cinq par seconde

ecran = Screen()
ecran.begin()
capteur = Distance()
capteur.begin()


def distance():
    """La distance en mm ; très grande quand rien n'est devant."""
    mm = capteur.read()
    return mm if mm > 0 else 9999


def dire(texte):
    print(texte)
    ecran.clear()
    ecran.title('Vitesse')
    ecran.text(texte)
    ecran.show()


def afficher(vitesse, record):
    ecran.clear()
    ecran.title('Vitesse')
    ecran.value('{:.2f}'.format(vitesse), unit='m/s')
    ecran.subtitle('Record {:.2f}'.format(record), color=GREEN)
    ecran.show()


vitesse = record = 0
afficher(0, 0)
print('Approcher la main de 60 cm à 20 cm')

while True:
    # 1. Attendre que la voie soit libre
    if distance() < LIGNE_LOIN:
        dire('Reculer')
        while distance() < LIGNE_LOIN:
            sleep_ms(5)
        afficher(vitesse, record)
    # 2. Attendre le passage de la première ligne
    while distance() >= LIGNE_LOIN:
        sleep_ms(5)
    debut = ticks_us()
    # 3. Attendre la seconde ligne, sauf si l'objet repart
    mm = distance()
    while LIGNE_PRES < mm < LIGNE_LOIN:
        sleep_ms(5)
        mm = distance()
    if mm > LIGNE_PRES:
        continue
    secondes = ticks_diff(ticks_us(), debut) / 1000000
    if secondes < DUREE_MIN_S:
        dire('Trop vite')
        sleep_ms(1500)
        afficher(vitesse, record)
        continue
    vitesse = LONGUEUR_M / secondes
    record = max(record, vitesse)
    print('{:.2f} m/s, en {:.2f} s'.format(vitesse, secondes))
    afficher(vitesse, record)
    sleep_ms(2500)
