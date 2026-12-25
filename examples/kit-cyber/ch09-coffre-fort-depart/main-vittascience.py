"""Kit cybersécurité, chapitre 9 : carte coffre-fort, programme de départ, version en blocs Vittascience.

D'après le livret Kit cybersécurité de Vittascience, chapitre 9, CC BY-NC-SA.

Programme de départ de la carte coffre-fort : c'est le programme de comparaison du chapitre 7, mais
la carte compare ce qu'elle reçoit à une empreinte (`hash_mdp`) laissée vide. Il reste à calculer
l'empreinte du mot de passe `password` avec la fonction `simple_hash` de la carte émettrice (en
l'affichant à l'écran ou dans la console) et à l'écrire à la place du texte vide. Tant que
l'empreinte est vide, un texte vide reçu par radio ouvre le coffre.
Correction : `../ch09-coffre-fort`.

Un servomoteur sur P10 joue le verrou. Au démarrage, le verrou est fermé (servo à -90°) et
l'écran affiche « fermé » ; quand l'empreinte reçue est la bonne, le servo passe à 0° (verrou
ouvert) et l'écran affiche « ouvert ». Le verrou ne se referme pas seul : appuyer sur RESET. L'écran
affiche aussi le titre « Coffre-fort » et le nom radio de la carte, avec les icônes d'activité
radio en haut.

Câblage du servomoteur : fil rouge sur 3V, fil noir sur GND, fil jaune sur P10.

Matériel : deux cartes STeaMi (coffre-fort et émettrice) et un servomoteur.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Radio
import machine
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_radio = Radio()
servo_p10 = machine.PWM(machine.Pin('P10'), freq=50, duty_u16=0)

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
    steami_screen.clear()
    steami_screen.title('Coffre-fort')
    steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
    steami_screen.text(str(etat), at='CENTER')
    steami_screen.show()

steami_radio.set_group(0)
FERME = -90
OUVERT = 0
hash_mdp = ''
servo_p10.duty_u16(int((1550 + min(max(FERME, -90), 90) * 950 / 90) * 65535 / 20000))
afficher('fermé')
steami_radio.show_activity(steami_screen)

while True:
    stringData = steami_radio_take(0)
    if stringData != None:
        if stringData == hash_mdp:
            servo_p10.duty_u16(int((1550 + min(max(OUVERT, -90), 90) * 950 / 90) * 65535 / 20000))
            afficher('ouvert')
    utime.sleep_ms(50)
