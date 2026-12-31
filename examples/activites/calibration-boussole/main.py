"""Activité « Calibrer la boussole » : le champ terrestre comme référence.

Le magnétomètre mesure le champ magnétique de la Terre, mais aussi celui des pièces aimantées
de la carte elle-même, qui tourne avec elle. Quand la carte tourne à plat, le champ terrestre
devrait décrire un cercle centré sur zéro (x et y en µT) ; le champ de la carte décale ce
cercle. Le centre du cercle est donc l'écart à corriger : sur chaque axe, il vaut (minimum +
maximum) / 2. Valeur corrigée = mesure - centre.

- A : pendant 15 secondes, tourner lentement la carte à plat, sur au moins un tour complet. Le
  programme garde le minimum et le maximum de x et de y, puis calcule le centre. Si la carte n'a
  pas assez tourné (moins de 25 µT entre le minimum et le maximum d'un axe), il le dit et
  abandonne la correction précédente.
- Ensuite, en continu : le cap brut et le cap corrigé (0 quand le haut de l'écran vise le nord
  magnétique, 90 vers l'est), et l'intensité du champ corrigé, avec son minimum et son maximum
  depuis la calibration. Si la correction est bonne, cette intensité change peu quand la carte
  tourne à plat, et le cap corrigé suit les directions connues (une boussole de référence, un
  plan de la salle).

Pour le lycée, la console donne aussi le demi-axe (maximum - minimum) / 2 de chaque axe, z
compris si la carte a aussi été basculée : des demi-axes différents montrent un cercle écrasé
en ellipse, que corrige un facteur d'échelle par axe, comme le fait `Compass.calibrate()`.

Le programme lit le magnétomètre par son pilote, sans la calibration que la carte a peut-être
enregistrée (clé `cm` de la zone de configuration) : il dit au démarrage si elle existe, et
mesure quand même le capteur seul. Il ne modifie rien sur la carte. Pour enregistrer une
calibration, l'exemple `compass_calibration.py` de micropython-steami-lib le fait
(`Compass.calibrate(12, save=True)`).

Matériel : le magnétomètre LIS2MDL et l'écran de la carte, sur toutes les révisions. Loin des
aimants, des câbles et des pièces métalliques.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

import math
from time import sleep_ms, ticks_diff, ticks_ms

from calibration import center, number
from show_lines import show_lines
from steami import Buttons, Screen, Steami

DUREE_MS = 15000  # durée de l'enregistrement
ETENDUE_MIN_UT = 25.0  # écart minimal entre le minimum et le maximum de x et de y

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()


def afficher(lignes):
    ecran.clear()
    show_lines(ecran, lignes)
    ecran.show()


magneto = Steami.lis2mdl()  # le pilote partagé, sans la calibration enregistrée
if magneto is None:
    print('Pas de magnétomètre : le LIS2MDL ne répond pas.')
    afficher(['Pas de', 'magnétomètre'])
    while True:
        sleep_ms(1000)

config = Steami.config()
enregistree = config.get_magnetometer_calibration() if config is not None else None
if enregistree is None:
    print("Aucune calibration de la boussole n'est enregistrée sur la carte.")
else:
    print('Une calibration de la boussole est enregistrée sur la carte.')
    print("Ce programme ne l'applique pas : il mesure le capteur seul.")
    afficher(['Calibration', 'enregistrée', 'non appliquée'])
    sleep_ms(2000)


def lire():
    """Le champ (x, y, z) en µT, ou None si la lecture échoue."""
    try:
        return magneto.magnetic_field_ut()
    except OSError:
        return None


def cap(x, y):
    """Cap en degrés, de 0 à 360, à plat : même formule que le pilote LIS2MDL (atan2(-x, y))."""
    return math.degrees(math.atan2(-x, y)) % 360


def enregistrer():
    """Minimums et maximums de x, y, z pendant DUREE_MS ; None si le capteur ne répond plus."""
    minimum = [float('inf')] * 3
    maximum = [float('-inf')] * 3
    debut = ticks_ms()
    while ticks_diff(ticks_ms(), debut) < DUREE_MS:
        champ = lire()
        if champ is None:
            return None
        for axe in range(3):
            minimum[axe] = min(minimum[axe], champ[axe])
            maximum[axe] = max(maximum[axe], champ[axe])
        reste = (DUREE_MS - ticks_diff(ticks_ms(), debut)) // 1000 + 1
        afficher(['Tourner', 'la carte', '{} s'.format(reste)])
        sleep_ms(50)
    return minimum, maximum


centre = None
intensite_min = intensite_max = None
afficher(['Boussole', 'A : calibrer'])
print('Appuyer sur A, puis tourner lentement la carte à plat pendant 15 s.')

while True:
    if boutons.was_pressed('A'):
        resultat = enregistrer()
        if resultat is None:
            print('Le magnétomètre ne répond plus.')
            afficher(['Mesure', 'impossible'])
            sleep_ms(2000)
            continue
        minimum, maximum = resultat
        cx = center(minimum[0], maximum[0], ETENDUE_MIN_UT)
        cy = center(minimum[1], maximum[1], ETENDUE_MIN_UT)
        for axe, nom in enumerate('xyz'):
            print(
                '{} : min {:.1f} max {:.1f} µT, demi-axe {:.1f} µT'.format(
                    nom, minimum[axe], maximum[axe], (maximum[axe] - minimum[axe]) / 2
                )
            )
        if cx is None or cy is None:
            # L'ancienne correction est abandonnée : le message reste à l'écran jusqu'à A.
            centre = None
            print('Pas assez tourné : faire au moins un tour complet, à plat, puis A.')
            afficher(['Tourner', 'davantage', 'A : recommencer'])
            continue
        centre = (cx, cy)
        intensite_min = intensite_max = None
        print('Centre (écart à corriger) : x={:.1f} y={:.1f} µT'.format(cx, cy))
        afficher(['Centre (uT)', 'x ' + number(cx, 1), 'y ' + number(cy, 1)])
        sleep_ms(3000)

    if centre is not None:
        champ = lire()
        if champ is not None:
            x, y = champ[0] - centre[0], champ[1] - centre[1]
            intensite = math.sqrt(x * x + y * y)
            if intensite_min is None:
                intensite_min = intensite_max = intensite
            intensite_min = min(intensite_min, intensite)
            intensite_max = max(intensite_max, intensite)
            afficher(
                [
                    'Brut {:d}'.format(round(cap(champ[0], champ[1])) % 360),
                    'Corrigé {:d}'.format(round(cap(x, y)) % 360),
                    '{:.1f} uT'.format(intensite),
                    '{:.0f} à {:.0f}'.format(intensite_min, intensite_max),
                ]
            )
    sleep_ms(200)
