"""Petit projet : une alarme de porte.

Deux cartes avec ce même programme. La première se fixe sur le cadre d'une porte, avec un aimant
collé sur la porte juste en face : au démarrage, y appuyer sur A, puis suivre l'écran, qui demande
d'appuyer sur A porte ouverte, puis porte fermée. La seconde reste avec soi : y appuyer sur B. Quand
la porte s'ouvre, l'aimant s'éloigne, et la seconde sonne. A arrête la sonnerie.

La première carte retient donc deux champs magnétiques, porte ouverte et porte fermée. Ensuite, elle
cherche duquel des deux la mesure est la plus proche : la place de l'aimant n'a pas à être précise.
S'il est trop loin pour changer le champ, elle demande de le rapprocher. Elle annonce sans arrêt
« 1 » (ouverte) ou « 0 » (fermée). La seconde peut donc aussi dire que la première ne répond
plus : une alarme en panne ne doit pas passer pour une porte fermée.

Pour aller plus loin : compter les ouvertures, ou prévenir quand la porte reste ouverte une minute.

Matériel : deux cartes, toutes les révisions, avec la pile radio BLE HCI Layer : magnétomètre, écran,
buzzer et boutons A et B. Un aimant.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Magnetometer, Radio, Screen, no_tone, tone
from steami_screen import GRAY, GREEN, RED

NOM = 'Porte'  # le même sur les deux cartes, différent de celui des voisins
ECART_UT = 30  # microteslas : entre ouverte et fermée, il en faut au moins autant

# L'écran d'abord : la radio réserve de la mémoire vive sur le tas.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
radio = Radio()


def afficher(titre, texte, couleur, bas=''):
    ecran.clear()
    ecran.title(titre)
    ecran.text(texte, color=couleur, scale=2)
    ecran.subtitle(bas)
    ecran.show()


def mesurer(capteur, consigne):
    """Le champ moyen, après un appui sur A."""
    afficher('Capteur', consigne, GRAY, 'Puis A')
    while not boutons.was_pressed('A'):
        sleep_ms(20)
    somme = 0
    for _ in range(10):
        somme += capteur.strength()
        sleep_ms(50)
    return somme / 10


def surveiller():
    """La carte de la porte : la mesure est-elle plus proche d'ouverte ou de fermée ?"""
    capteur = Magnetometer()
    capteur.begin()
    ouvert = ferme = 0
    while abs(ferme - ouvert) < ECART_UT:
        ouvert = mesurer(capteur, 'Ouvrir')
        ferme = mesurer(capteur, 'Fermer')
        print('Ouverte :', round(ouvert), 'uT, fermée :', round(ferme), 'uT')
        if abs(ferme - ouvert) < ECART_UT:
            print("L'aimant est trop loin")
            afficher('Capteur', 'Rapprocher', RED, "l'aimant")
            sleep_ms(2500)

    avant = None
    while True:
        champ = capteur.strength()
        ouverte = abs(champ - ouvert) < abs(champ - ferme)
        if ouverte != avant:
            avant = ouverte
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
ecran.text('A : sur la porte', color=GREEN)
ecran.subtitle('B : avec moi')
ecran.show()
print('A : carte de la porte. B : carte à garder avec soi')

if boutons.wait_for_press() == 'B':
    afficher('Alarme', 'Écoute...', GRAY)
    recevoir()
else:
    surveiller()
