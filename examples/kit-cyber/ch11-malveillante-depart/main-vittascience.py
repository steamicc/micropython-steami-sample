"""Kit cybersécurité, chapitre 11 : carte malveillante, programme de départ, version en blocs Vittascience.

D'après le livret Kit cybersécurité de Vittascience, chapitre 11, CC BY-NC-SA.

Programme de départ de la carte malveillante : le client du chapitre 10, sans injection. Il reste à
remplacer le calcul par un texte en trois lignes (le calcul `1+1`, un saut de ligne, une instruction
Python, un saut de ligne, une instruction) qui dessine une tête de mort sur l'écran du serveur
du chapitre 10. Correction : `../ch11-malveillante`.

Au démarrage, et à chaque appui sur le bouton A, la carte envoie au serveur la requête `CALCUL`
avec l'expression `3*(2+7)`. Quand la réponse `RESULTAT` arrive, le résultat défile sur l'écran ;
les autres messages sont ignorés. L'écran affiche le titre « Malveillante » et le nom radio de la
carte, avec les icônes d'activité radio en haut.

Un envoi bloque la carte environ 0,8 s pour un message de 22 octets au plus, puis 0,6 s par tranche
de 22 octets en plus (mesuré sur V1c), et jusqu'à 3 s de plus si d'autres cartes émettent : le
programme teste « a été appuyé » (le bouton appuyé depuis le dernier test), pas « est appuyé ».

Matériel : deux cartes STeaMi (serveur du chapitre 10 et malveillante).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Radio
from steami import Screen
from steami import Buttons
import utime

steami_screen = Screen()
steami_screen.begin()
steami_radio = Radio()
steami_buttons = Buttons()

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
steami_screen.clear()
steami_screen.title('Malveillante')
steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
steami_screen.show()
steami_radio.show_activity(steami_screen)
steami_radio.send_value('CALCUL', '3*(2+7)')

while True:
    if steami_buttons.was_pressed('A'):
        steami_radio.send_value('CALCUL', '3*(2+7)')
    name, value = steami_radio_take(2)
    if name != None:
        if name == 'RESULTAT':
            steami_screen.scroll(str(value))
    utime.sleep_ms(50)
