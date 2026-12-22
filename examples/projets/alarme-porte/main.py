"""Petit projet : une alarme de porte.

Deux cartes avec ce même programme. La première se fixe sur le cadre d'une porte, avec un aimant
collé sur la porte juste en face : au démarrage, y appuyer sur A, porte fermée. La seconde reste
avec soi : y appuyer sur B. Quand la porte s'ouvre, l'aimant s'éloigne, et la seconde sonne. A
arrête la sonnerie.

La première carte mesure le champ magnétique porte fermée, puis surveille l'écart. Elle annonce sans
arrêt « 1 » (ouverte) ou « 0 » (fermée). La seconde peut donc aussi dire que la première ne répond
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
ECART_UT = 30  # microteslas : un écart plus grand veut dire que l'aimant a bougé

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


def surveiller():
    """La carte de la porte : compare le champ magnétique à celui de la porte fermée."""
    capteur = Magnetometer()
    capteur.begin()
    somme = 0
    for _ in range(10):
        somme += capteur.strength()
        sleep_ms(50)
    ferme = somme / 10
    print('Porte fermée :', round(ferme), 'uT')

    avant = None
    while True:
        ouverte = abs(capteur.strength() - ferme) > ECART_UT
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
print('A : carte de la porte (fermée). B : carte à garder avec soi')

if boutons.wait_for_press() == 'B':
    afficher('Alarme', 'Écoute...', GRAY)
    recevoir()
else:
    afficher('Capteur', 'Réglage', GRAY)
    surveiller()
