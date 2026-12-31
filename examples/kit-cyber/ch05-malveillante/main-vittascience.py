"""Kit cybersécurité, chapitre 5 : carte malveillante, version en blocs Vittascience.

D'après le livret Kit cybersécurité de Vittascience, chapitre 5, CC BY-NC-SA.

Carte malveillante : elle écoute sans rien envoyer. Tous les messages entendus s'écrivent dans la
console (nom et valeur), même chiffrés. La carte retient l'identifiant de la dernière
`demande_solde` ; quand la `reponse_solde` arrive, elle compose « identifiant : solde », l'écrit
dans la console et le fait défiler sur l'écran. L'écran affiche le titre « Malveillante » et le
nom radio de la carte, avec les icônes d'activité radio en haut.

Elle se joue avec le client et le serveur du chapitre 4, et reste la même au chapitre 6 : sa
console y montre alors des textes chiffrés et rien ne défile.

Matériel : trois cartes STeaMi (client, serveur et malveillante).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Radio
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_radio = Radio()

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

steami_radio_asked.append(2)

steami_radio.set_group(0)
solde = ''
identifiant = ''
steami_screen.clear()
steami_screen.title('Malveillante')
steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
steami_screen.show()
steami_radio.show_activity(steami_screen)

while True:
    name, value = steami_radio_take(2)
    if name != None:
        print(str(name) + ' : ' + str(value))
        if name == 'demande_solde':
            identifiant = value
        elif name == 'reponse_solde':
            solde = value
            texte = str(identifiant) + ' : ' + str(solde)
            print(str(texte))
            steami_screen.scroll(str(texte))
    utime.sleep_ms(50)
