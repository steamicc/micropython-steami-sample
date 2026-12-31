"""Kit cybersécurité, chapitre 12 : carte serveur, programme de départ, version en blocs Vittascience.

D'après le livret Kit cybersécurité de Vittascience, chapitre 12, CC BY-NC-SA.

Programme de départ du serveur filtré : le serveur du chapitre 10, sans filtre. Il reste à écrire la
fonction `est_valide` (vrai seulement si chaque caractère du texte est dans `0123456789+-/*()`)
et à ne lancer `exec` que si elle rend vrai. Correction : `../ch12-serveur`.

À chaque requête `CALCUL`, le serveur exécute avec
`exec` l'expression reçue (`resultat = ` suivi du texte) et renvoie `RESULTAT` avec la valeur de
la variable `resultat` ; si l'exécution échoue, il renvoie `erreur` (le `try` évite que l'erreur
arrête le programme). L'écran affiche le titre « Serveur » et le nom radio de la carte, avec les
icônes d'activité radio en haut.

Le serveur exécute le texte reçu avec `exec`, sans le vérifier : c'est la faille du chapitre.
Dans le texte exécuté, l'écran de la carte s'appelle `steami_screen` : le chapitre 11 s'en sert
pour l'injection.

Matériel : deux cartes STeaMi (client du chapitre 10 ou malveillante, et serveur).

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
resultat = 0
steami_screen.clear()
steami_screen.title('Serveur')
steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
steami_screen.show()
steami_radio.show_activity(steami_screen)

while True:
    name, value = steami_radio_take(2)
    if name != None:
        if name == 'CALCUL':
            try:
                exec('resultat = ' + str(value))
                steami_radio.send_value('RESULTAT', resultat)
            except:
                steami_radio.send_value('RESULTAT', 'erreur')
    utime.sleep_ms(50)
