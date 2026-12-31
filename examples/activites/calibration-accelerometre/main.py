"""Activité « Calibrer l'accéléromètre » : la pesanteur comme référence.

Posée à plat, écran vers le haut, la carte devrait mesurer (0, 0, -1) g : la pesanteur tire
vers le bas, à travers l'écran. Le programme mesure la moyenne de 50 lectures sur chaque axe,
affiche l'écart à cette référence (écart = mesure - référence), puis la valeur corrigée en
continu (valeur corrigée = mesure - écart). Une autre position de la carte (posée sur un bord,
par exemple) sert à vérifier la correction : un axe doit alors donner +1 ou -1 g, les deux
autres 0.

- A : mesurer, carte à plat, écran vers le haut (à refaire à volonté).
- B : pour le lycée, après A, mesurer la carte retournée, écran vers le bas (référence +1 g
  sur z).
  Avec les deux mesures de z, le programme calcule un gain et un décalage :
  valeur corrigée = mesure x gain + décalage.

Le programme lit l'accéléromètre par son pilote, sans la calibration que la carte a peut-être
enregistrée (clé `ca` de la zone de configuration) : il dit au démarrage si elle existe, et
mesure quand même l'écart du capteur seul. Il ne modifie rien sur la carte. Pour enregistrer
une calibration, l'outil `calibrate_accelerometer.py` de micropython-steami-lib le fait.

Matériel : l'accéléromètre ISM330DL et l'écran de la carte, sur toutes les révisions. Une
table bien horizontale (un niveau à bulle aide à le vérifier).

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from calibration import mean, number, two_point
from show_lines import show_lines
from steami import Buttons, Screen, Steami

NB_MESURES = 50  # lectures moyennées pour une mesure
PAUSE_MS = 20  # entre deux lectures
REFERENCE = (0.0, 0.0, -1.0)  # g, carte à plat, écran vers le haut
REFERENCE_Z_BAS = 1.0  # g sur z, carte retournée, écran vers le bas
ECART_MIN_Z = 1.0  # g : les deux mesures de z doivent être assez éloignées

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()


def afficher(lignes):
    ecran.clear()
    show_lines(ecran, lignes)
    ecran.show()


imu = Steami.ism330dl()  # le pilote partagé, sans la calibration enregistrée
if imu is None:
    print("Pas d'accéléromètre : l'ISM330DL ne répond pas.")
    afficher(['Pas', "d'accéléromètre"])
    while True:
        sleep_ms(1000)

config = Steami.config()
enregistree = config.get_accelerometer_calibration() if config is not None else None
if enregistree is None:
    print("Aucune calibration de l'accéléromètre n'est enregistrée sur la carte.")
else:
    print(
        'Calibration enregistrée sur la carte : ox={:.3f} oy={:.3f} oz={:.3f} g.'.format(
            enregistree['ox'], enregistree['oy'], enregistree['oz']
        )
    )
    print("Ce programme ne l'applique pas : il mesure le capteur seul.")
    afficher(['Calibration', 'enregistrée', 'non appliquée'])
    sleep_ms(2000)


def lire():
    """Une lecture (x, y, z) en g, ou trois nan si elle échoue."""
    try:
        return imu.acceleration_g()
    except OSError:
        nan = float('nan')
        return (nan, nan, nan)


def mesurer():
    """Moyenne de NB_MESURES lectures sur chaque axe."""
    lectures = []
    for _ in range(NB_MESURES):
        lectures.append(lire())
        sleep_ms(PAUSE_MS)
    return tuple(mean([lecture[axe] for lecture in lectures]) for axe in range(3))


def valide(valeurs):
    return all(v == v for v in valeurs)  # faux pour nan


ecart = None
z_haut = None
afficher(['À plat', 'écran en haut', 'A : mesurer'])
print('Poser la carte à plat, écran vers le haut, puis appuyer sur A.')

while True:
    if boutons.was_pressed('A'):
        afficher(['Mesure...', 'ne pas bouger'])
        moyenne = mesurer()
        if not valide(moyenne):
            print("Mesure impossible : l'accéléromètre ne répond plus.")
            afficher(['Mesure', 'impossible'])
            sleep_ms(2000)
            continue
        ecart = tuple(moyenne[axe] - REFERENCE[axe] for axe in range(3))
        z_haut = moyenne[2]
        print('Mesure (g)   : x={:.3f} y={:.3f} z={:.3f}'.format(*moyenne))
        print('Référence (g): x={:.3f} y={:.3f} z={:.3f}'.format(*REFERENCE))
        print('Écart (g)    : x={:.3f} y={:.3f} z={:.3f}'.format(*ecart))
        afficher(
            [
                'Écart (g)',
                'x ' + number(ecart[0], 3),
                'y ' + number(ecart[1], 3),
                'z ' + number(ecart[2], 3),
            ]
        )
        sleep_ms(3000)

    if boutons.was_pressed('B'):
        if z_haut is None:
            print("Mesurer d'abord la carte écran en haut (A).")
            afficher(['Mesurer', "d'abord", 'avec A'])
            sleep_ms(3000)
            continue
        afficher(['Écran en bas', 'Mesure...', 'ne pas bouger'])
        sleep_ms(2000)  # le temps de retourner la carte
        moyenne = mesurer()
        z_bas = moyenne[2]
        if z_bas != z_bas:  # nan
            print("Mesure impossible : l'accéléromètre ne répond plus.")
            afficher(['Mesure', 'impossible'])
        else:
            print('Écran en bas : z={:.3f} g (référence {:.1f} g).'.format(z_bas, REFERENCE_Z_BAS))
            resultat = two_point(z_haut, REFERENCE[2], z_bas, REFERENCE_Z_BAS, ECART_MIN_Z)
            if resultat is None:
                print('Mesures trop proches : la carte était-elle bien retournée ?')
                afficher(['Mesures', 'trop proches'])
            else:
                gain, decalage = resultat
                print('Axe z : gain={:.4f} décalage={:.4f} g.'.format(gain, decalage))
                afficher(['Axe z', 'gain {:.4f}'.format(gain), 'déc. ' + number(decalage, 4)])
        sleep_ms(4000)

    if ecart is not None:
        brute = lire()
        corrigee = tuple(brute[axe] - ecart[axe] for axe in range(3))
        if valide(corrigee):
            afficher(
                [
                    'Corrigé (g)',
                    'x ' + number(corrigee[0], 3),
                    'y ' + number(corrigee[1], 3),
                    'z ' + number(corrigee[2], 3),
                    'A : refaire',
                ]
            )
    sleep_ms(200)
