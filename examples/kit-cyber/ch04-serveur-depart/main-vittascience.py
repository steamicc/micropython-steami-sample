"""Kit cybersécurité, chapitre 4 : carte serveur, programme de départ, version en blocs Vittascience.

D'après le livret Kit cybersécurité de Vittascience, chapitre 4, CC BY-NC-SA.

Programme de départ de la carte serveur : le livret donne ici le programme complet, qui ne
diffère de la correction que par la taille des messages de la micro:bit (64 au lieu de 128),
réglage qui n'existe pas sur la STeaMi (messages de 128 octets au plus). Il est donc
identique à la correction. Rôle : voir `../ch04-serveur`.

Carte serveur (la banque). À chaque requête `demande_solde`, le serveur cherche l'identifiant
reçu dans la liste `identifiants` et renvoie `reponse_solde` avec le solde de même position dans
la liste `soldes` ; si l'identifiant est inconnu, il renvoie -999 (le `try` évite que l'erreur
de la recherche arrête le programme). Les soldes sont écrits en lettres, ce qui prépare le
chapitre 6. L'écran affiche le titre « Serveur » et le nom radio de la carte, avec les icônes
d'activité radio en haut.

Matériel : deux cartes STeaMi (client et serveur).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . run main-vittascience.py`.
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
identifiants = ['abcdef', 'ghijkl', 'mnopqr', 'stuvwx']
soldes = ['cent vingt cinq', 'quarante six', 'mille trois cents quarante quatre', 'trois']
steami_screen.clear()
steami_screen.title('Serveur')
steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
steami_screen.show()
steami_radio.show_activity(steami_screen)

while True:
    name, value = steami_radio_take(2)
    if name != None:
        if name == 'demande_solde':
            try:
                index_solde = identifiants.index(value)
                steami_radio.send_value('reponse_solde', soldes[int(index_solde)])
            except:
                steami_radio.send_value('reponse_solde', -999)
    utime.sleep_ms(50)
