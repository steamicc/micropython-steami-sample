"""Petit projet : une alarme de porte.

Deux cartes avec ce même programme. La première se fixe sur le cadre d'une porte, avec un aimant
collé sur la porte juste en face : au démarrage, y appuyer sur A, puis suivre l'écran, qui demande
d'appuyer sur A porte ouverte, puis porte fermée. La seconde reste avec soi : y appuyer sur B. Quand
la porte s'ouvre, l'aimant s'éloigne, et la seconde sonne. A arrête la sonnerie.

La première carte retient le champ magnétique porte ouverte, sur les trois axes x, y et z. La force
seule ne suffit pas : selon sa place, un aimant l'augmente ou la diminue. Ensuite, la porte est
fermée quand le champ a beaucoup changé, quel que soit le sens de l'aimant, et ouverte quand il est
presque revenu. Entre les deux limites, l'état ne change pas : l'alarme n'hésite pas. Une fois le
champ retenu, la carte ne doit plus bouger. Porte fermée, si l'aimant est trop loin, elle demande de
le rapprocher.

Elle annonce sans arrêt « 1 » (ouverte) ou « 0 » (fermée). La seconde peut donc aussi dire que la
première ne répond plus, ou que son capteur est en panne : une alarme en panne ne doit pas passer
pour une porte fermée.

Pour aller plus loin : compter les ouvertures, ou prévenir quand la porte reste ouverte une minute.

Matériel : deux cartes, toutes les révisions, avec la pile radio BLE HCI Layer : magnétomètre, écran,
buzzer et boutons A et B. Un aimant.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from math import isnan
from time import sleep_ms

from steami import Buttons, Magnetometer, Radio, Screen, no_tone, tone
from steami_screen import GRAY, GREEN, RED

NOM = 'Porte'  # le même sur les deux cartes, différent de celui des voisins
LIMITE_UT = 350  # microteslas : ouverte en dessous, fermée au double

# L'écran d'abord : la radio réserve de la mémoire vive sur le tas.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
radio = Radio()


def afficher(titre, texte, couleur, bas=''):
    ecran.clear()
    ecran.title(titre)
    # En grand, sauf si le texte est trop large pour l'écran
    en_grand = ecran.text_width(texte, 2) <= ecran.width * 3 // 4
    ecran.text(texte, color=couleur, scale=2 if en_grand else 1)
    ecran.subtitle(bas)
    ecran.show()


def mesurer(capteur, consigne):
    """Le champ moyen sur les trois axes, après un appui sur A."""
    afficher('Capteur', consigne, GRAY, 'Puis A')
    boutons.was_pressed('A')  # oublier un appui fait trop tôt
    while not boutons.was_pressed('A'):
        sleep_ms(20)
    x = y = z = 0
    for _ in range(10):
        champ = capteur.read()
        x += champ.x / 10
        y += champ.y / 10
        z += champ.z / 10
        sleep_ms(50)
    return x, y, z


def ecart(a, b):
    """Ce qui sépare deux champs : la somme des différences sur les trois axes."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


def surveiller():
    """La carte de la porte : l'aimant change-t-il assez le champ ?"""
    capteur = Magnetometer()
    capteur.begin()
    while True:
        ouvert = mesurer(capteur, 'Ouvrir')
        effet = ecart(mesurer(capteur, 'Fermer'), ouvert)
        if isnan(effet):
            print('Le magnétomètre ne répond pas')
            afficher('Capteur', 'Absent', RED)
            sleep_ms(2500)
            continue
        print("Effet de l'aimant :", round(effet), 'uT')
        if effet > 2 * LIMITE_UT:
            break
        print("L'aimant est trop loin")
        afficher('Capteur', 'Rapprocher', RED, "l'aimant")
        sleep_ms(2500)

    ouverte = None
    while True:
        champ = capteur.read()
        change = ecart((champ.x, champ.y, champ.z), ouvert)
        if isnan(change) and ouverte is not None:
            # Le capteur ne répond plus : se taire, l'autre carte dira « Muet »
            ouverte = None
            radio.stop_advertising()
            print('Le magnétomètre ne répond pas')
            afficher('Capteur', 'Absent', RED)
        avant = ouverte
        if change > 2 * LIMITE_UT:
            ouverte = False
        elif change < LIMITE_UT:
            ouverte = True
        if ouverte != avant:
            radio.advertise(NOM, 1 if ouverte else 0)
            print('Ouverte' if ouverte else 'Fermée')
            afficher('Capteur', 'Ouverte' if ouverte else 'Fermée', RED if ouverte else GREEN)
        sleep_ms(100)


def recevoir():
    """La carte que l'on garde : sonne quand la porte s'ouvre."""
    radio.listen()
    avant = None
    sonne = False
    while True:
        etat = radio.value(NOM)  # 1, 0, ou None si le capteur ne répond plus
        if etat != avant:
            avant = etat
            sonne = etat == 1
            if etat is None:
                print('Capteur muet')
                afficher('Alarme', 'Muet', GRAY, 'Capteur ?')
            elif etat == 1:
                print('Ouverte !')
                afficher('Alarme', 'Ouverte', RED, 'A : silence')
            else:
                print('Fermée')
                afficher('Alarme', 'Fermée', GREEN)
        if boutons.was_pressed('A'):
            sonne = False
            no_tone()
        if sonne:
            tone(1200, 120)
            sleep_ms(180)
            tone(900, 120)
            sleep_ms(180)
        else:
            sleep_ms(50)


ecran.clear()
ecran.title('Alarme')
ecran.text('A : la porte', color=GREEN)
ecran.subtitle('B : avec moi')
ecran.show()
print('A : carte de la porte. B : carte à garder avec soi')

if boutons.wait_for_press() == 'B':
    afficher('Alarme', 'Écoute...', GRAY)
    recevoir()
else:
    surveiller()
