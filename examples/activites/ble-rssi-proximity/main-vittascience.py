"""Détecteur de proximité BLE, version en blocs Vittascience.

Même détecteur que `main.py` : deux cartes font tourner le même programme. Pendant le compte à
rebours de 10 s du démarrage, tenir le bouton UP du D-PAD fait de la carte la balise
« Beacon_M1 ». Sinon elle devient le scanner, qui moyenne le RSSI de la balise (2 mesures) et
l'affiche en jauge de proximité de 0 à 100 % (rouge au-dessus de 70 %, claire au-dessus de
40 %, grise en dessous), redessinée toutes les 3 réceptions.

C'est le programme en blocs de la page Activités du wiki, écrit comme les blocs le régénèrent
avec les blocs Bluetooth (`steami.Radio`) ; `main.py` est la version complète (aioble et
asyncio). La balise annonce le nom seul, toutes les 50 ms, en annonce non connectable : la
même trame que `main.py` et le croquis Arduino, donc une balise et un scanner de versions
différentes se comprennent. Il diffère de `main.py` :
  - la balise annonce sans arrêt, sans la relance toutes les 100 ms ;
  - le scanner écoute sans arrêt (au lieu de scans de 500 ms) et regarde toutes les 50 ms si
    une annonce de la balise est arrivée : il compte une mesure de RSSI par tour au plus, la
    dernière reçue, au lieu de chaque annonce.

Matériel : 2 cartes STeaMi (n'importe quelle révision), radio BLE, bouton UP du D-PAD et
écran de la carte.

Firmware STeaMi MicroPython v0.64.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Buttons, Radio, Screen
from steami_screen import GRAY, LIGHT, RED
from time import sleep_ms

ecran = Screen()
ecran.begin()
boutons = Buttons()
radio = Radio()


def rssi_vers_proximite(rssi):
    borne = max(RSSI_MIN, min(RSSI_MAX, rssi))
    rapport = (borne - RSSI_MIN) / (RSSI_MAX - RSSI_MIN)
    pourcentage = rapport * 100
    return int(pourcentage)


def couleur_proximite(proximite):
    if proximite > 70:
        return RED
    if proximite > 40:
        return LIGHT
    return GRAY


def moyenne_rssi(rssi):
    mesures_rssi.append(rssi)
    if len(mesures_rssi) > RSSI_SAMPLES:
        mesures_rssi.pop(0)
    return sum(mesures_rssi) // len(mesures_rssi)


NOM_BALISE = 'Beacon_M1'
RSSI_SAMPLES = 2
RSSI_MIN = -90
RSSI_MAX = -30
CHOIX_MODE_S = 10
mesures_rssi = []
print('Tenir le bouton HAUT pour le mode BALISE, le relâcher pour le mode SCANNER.')
est_balise = False
for reste in range(CHOIX_MODE_S, 0, -1):
    ecran.clear()
    ecran.title('CHOIX MODE')
    ecran.subtitle('HAUT : BALISE', 'sinon : SCANNER', str(reste) + 's...')
    ecran.show()
    sleep_ms(1000)
    if boutons.is_pressed('UP'):
        print('Bouton HAUT tenu -> mode BALISE')
        est_balise = True
        break
if not est_balise:
    print('Bouton HAUT relâché -> mode SCANNER')
ecran.clear()
if est_balise:
    ecran.title('MODE BALISE')
else:
    ecran.title('MODE SCANNER')
ecran.subtitle('Démarrage...')
ecran.show()
sleep_ms(1000)
if est_balise:
    radio.set_interval(50)
    radio.advertise(NOM_BALISE)
    print('Mode balise : annonce sous le nom ' + NOM_BALISE)
    while True:
        ecran.clear()
        ecran.title('BALISE')
        ecran.subtitle(NOM_BALISE, 'En émission')
        ecran.show()
        sleep_ms(1000)
else:
    radio.listen()
    compteur_affichage = 0
    while True:
        if radio.received(NOM_BALISE):
            rssi = radio.rssi(NOM_BALISE)
            rssi_courant = moyenne_rssi(rssi)
            print('RSSI : ' + str(rssi) + ' dBm, moyenne : ' + str(rssi_courant) + ' dBm')
            compteur_affichage = compteur_affichage + 1
            # L'écran est redessiné toutes les 3 réceptions de la balise.
            if compteur_affichage >= 3:
                compteur_affichage = 0
                proximite = rssi_vers_proximite(rssi_courant)
                ecran.clear()
                ecran.title('PROXIMITÉ')
                ecran.gauge(proximite, 0, 100, color=couleur_proximite(proximite))
                ecran.value(str(rssi_courant), unit='dBm')
                ecran.subtitle(str(proximite) + '%')
                ecran.show()
        sleep_ms(50)
