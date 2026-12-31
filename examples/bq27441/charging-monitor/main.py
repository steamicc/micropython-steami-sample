"""Jauge de batterie : le tableau de bord de charge sur l'écran.

Le signe du courant dit si la batterie se charge. L'écran montre l'état en titre, la charge en
pourcentage, une barre de progression, le courant et une estimation du temps restant jusqu'à la
charge complète (en charge) ou jusqu'à la batterie vide (sur batterie).

La jauge donne un courant moyen positif quand la batterie se charge et négatif quand elle se
décharge. À moins de 5 mA dans un sens ou dans l'autre (la zone morte de la jauge), la batterie
est au repos : pleine, ou chargée et déchargée au même rythme. L'état s'écrit aussi chaque
seconde sur la console série (`mpremote`) :
  En charge, 82 %, +120 mA, plein 45min

Brancher et débrancher le câble USB pour voir l'état changer : le courant moyen met quelques
secondes à se stabiliser.

Matériel : la jauge BQ27441, sur le bus I2C interne de toutes les révisions, et l'écran de la
carte (SSD1327 128x128 sur V1a et V1b, GC9A01 rond 240x240 sur V1c). La jauge ne répond qu'avec
une batterie branchée. Aucun montage. Si la jauge ne répond pas, le programme l'écrit sur la
console et sur l'écran, et s'arrête.

`steami.Screen` s'adapte à l'écran trouvé. `begin()` de l'écran vient en premier : l'image de
l'écran de la V1c fait 28 800 octets d'un seul bloc, plus facile à obtenir tant que la mémoire
est libre.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from bq27441 import BQ27441
from steami import Screen, Steami
from steami_screen import GREEN, LIGHT, RED, WHITE, YELLOW

ecran = Screen()
ecran.begin()  # réserve l'image en mémoire, au début du programme

# Sous ce courant, dans un sens ou dans l'autre, la batterie est au repos.
COURANT_REPOS_MA = 5
PERIODE_MS = 1000

# Les estimations plus longues s'écrivent ">99h" : à quelques mA, l'estimation se compte en
# jours.
DUREE_MAX_MIN = 99 * 60 + 59


def formater_duree(minutes):
    """Rend "1h25", "40min" ou ">99h" pour une durée en minutes.

    Le format reste court : la ligne la plus longue, "vide 99h59" (10 caractères), tient sur la
    dernière ligne de l'écran de 128 px de la V1a et de la V1b, qui coupe les lignes plus
    longues.
    """
    if minutes > DUREE_MAX_MIN:
        return '>99h'
    if minutes >= 60:
        return '{}h{:02d}'.format(minutes // 60, minutes % 60)
    return '{}min'.format(minutes)


def afficher_sans_jauge():
    """Montre que la jauge ne répond pas."""
    ecran.clear()
    ecran.title('Batterie')
    ecran.text('Pas de jauge', at='CENTER', color=RED)
    ecran.show()


def lire_etat():
    """Lit la jauge et rend (titre, pourcentage, couleur de la barre, courant, estimation)."""
    courant_ma = jauge.current_average()
    pourcentage = jauge.state_of_charge()

    titre = 'Repos'
    couleur_barre = LIGHT
    estimation = ''

    if courant_ma > COURANT_REPOS_MA:
        titre = 'En charge'
        couleur_barre = GREEN
        # Temps jusqu'à la charge complète : la capacité qui manque, au courant actuel.
        pleine = jauge.capacity_full()
        restante = jauge.capacity_remaining()
        if pleine > restante:
            estimation = 'plein ' + formater_duree((pleine - restante) * 60 // courant_ma)
    elif courant_ma < -COURANT_REPOS_MA:
        titre = 'Sur batterie'
        couleur_barre = RED if pourcentage <= 20 else YELLOW
        # Temps jusqu'à la batterie vide : la capacité restante, au courant actuel.
        restante = jauge.capacity_remaining()
        estimation = 'vide ' + formater_duree(restante * 60 // -courant_ma)
    elif pourcentage >= 100:
        titre = 'Plein'
        couleur_barre = GREEN

    return titre, pourcentage, couleur_barre, '{:+d} mA'.format(courant_ma), estimation


try:
    jauge = BQ27441(Steami.i2c())  # le bus interne de la carte
except OSError:
    jauge = None

if jauge is None:
    print('BQ27441 absent : vérifier le câblage.')
    afficher_sans_jauge()
    raise SystemExit

while True:
    try:
        titre, pourcentage, couleur_barre, courant, estimation = lire_etat()
    except OSError:
        # La jauge ne répond plus quand la batterie est retirée : réessayer à l'affichage
        # suivant.
        print('Lecture du BQ27441 impossible.')
        afficher_sans_jauge()
        sleep_ms(PERIODE_MS)
        continue

    ecran.clear()
    ecran.title(titre)
    # y_offset -12 (en unités de 128 px) pour les deux, comme l'exemple ScreenBattery de la
    # bibliothèque Arduino de la carte : la valeur, la barre et deux lignes de sous-titre
    # tiennent ensemble.
    ecran.value(pourcentage, unit='%', at='CENTER', color=WHITE, scale=2, y_offset=-12)
    ecran.bar(pourcentage, max_val=100, y_offset=-12, color=couleur_barre)
    ecran.subtitle(courant, estimation)
    ecran.show()

    if estimation:
        print('{}, {} %, {}, {}'.format(titre, pourcentage, courant, estimation))
    else:
        print('{}, {} %, {}'.format(titre, pourcentage, courant))

    sleep_ms(PERIODE_MS)
