"""Kit cybersécurité, chapitre 9 : carte coffre-fort, version en blocs Vittascience.

D'après le livret Kit cybersécurité de Vittascience, chapitre 9, CC BY-NC-SA.

Carte coffre-fort : un servomoteur, sur la sortie 1 du module Jacdac Servo, joue le verrou. Au
démarrage, le verrou est fermé (servo à 0°) et l'écran affiche « fermé ». La carte ne garde plus le
mot de passe mais son empreinte (`77323989`, celle de `password`). Chaque chaîne reçue est comparée
à cette empreinte : si elle est identique, le servo passe à 90° (verrou ouvert) et l'écran affiche
« ouvert ». Avec le programme du chapitre 7 sur l'émettrice, qui envoie le mot de passe en clair, le
coffre reste fermé. Le verrou ne se referme pas seul : appuyer sur RESET pour le refermer. Les
angles sont ceux du livret : 0° et 90°. L'écran affiche aussi le titre « Coffre-fort » et le nom
radio de la carte, avec les icônes d'activité radio en haut.

Le rectangle noir efface l'écran sauf la bande du haut, où la radio dessine ses icônes : « effacer
l'écran » effacerait aussi l'icône de réception.

Matériel : deux cartes STeaMi (coffre-fort et émettrice), les modules Servo et Power du kit Jacdac B
de KittenBot et un servomoteur.

Branchement : les deux modules sur le connecteur Jacdac de la carte, le servomoteur sur la sortie 1
du module Servo, le chargeur sur le module Power. Le connecteur de la carte ne fournit pas assez de
courant pour un servomoteur : sans le module Power, le programme affiche une ligne J05.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`. L'éditeur
Vittascience l'installe lui-même.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Radio
from jacdac import Servo
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_radio = Radio()
jacdac_servo_1 = Servo(output=1)

def steami_radio_take(want):
    if not steami_radio_pending:
        heard = steami_radio.receive()
        if heard != None:
            steami_radio_pending.append(heard)
            steami_radio_seen.clear()
    if not steami_radio_pending:
        return None if want < 2 else (None, None)
    message = steami_radio_pending[0]
    if message[0] == 0:
        kind = 0
    elif message[0] == 3 and message[1] == '':
        kind = 3
    elif message[1]:
        kind = 2
    else:
        kind = 1
    if kind == want:
        steami_radio_pending.pop(0)
        return message[2] if want < 2 else (message[1], message[2])
    if kind not in steami_radio_asked or len([w for w in steami_radio_seen if w == want]) >= len([k for k in steami_radio_asked if k == want]):
        steami_radio_pending.pop(0)
    else:
        steami_radio_seen.append(want)
    return None if want < 2 else (None, None)

steami_radio_pending = []
steami_radio_asked = []
steami_radio_seen = []

steami_radio_asked.append(0)

def afficher(etat):
    steami_screen.rect(steami_screen.u(0), steami_screen.u(13), steami_screen.u(128), steami_screen.u(115), color=(0, 0, 0), fill=True)
    steami_screen.title('Coffre-fort')
    steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
    steami_screen.text(str(etat), at='CENTER')
    steami_screen.show()

steami_radio.set_group(0)
FERME = 0
OUVERT = 90
hash_mdp = '77323989'
jacdac_servo_1.set_angle(FERME)
afficher('fermé')
steami_radio.show_activity(steami_screen)

while True:
    stringData = steami_radio_take(0)
    if stringData != None:
        if stringData == hash_mdp:
            jacdac_servo_1.set_angle(OUVERT)
            afficher('ouvert')
    utime.sleep_ms(50)
