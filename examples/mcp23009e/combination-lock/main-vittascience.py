"""D-PAD : la serrure à combinaison, version en blocs.

Écrit comme les blocs le régénèrent. Haut, haut, bas, gauche, droite ouvre la serrure : la LED
s'allume en vert. Une erreur remet tout à zéro.

Matériel : la croix, l'écran, la LED et le buzzer de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Buttons
from steami import Led
from steami import Screen
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()
steami_led = Led()


def afficher(titre, texte):
    steami_screen.clear()
    steami_screen.title(str(titre))
    steami_screen.text(str(texte), at='CENTER')
    steami_screen.show()


secret = ['UP', 'UP', 'DOWN', 'LEFT', 'RIGHT']
rang = 0
afficher('Serrure', 'Fermée')
while True:
    bouton = steami_buttons.wait_for_press()
    attendu = secret[int(rang)]
    if bouton == attendu:
        rang = rang + 1
        tone(int(880), int(60))
        afficher('Serrure', str(rang) + ' sur ' + str(len(secret)))
    else:
        rang = 0
        tone(int(200), int(300))
        afficher('FAUX', 'Recommencer')
    if rang == len(secret):
        print('OUVERT')
        steami_led.on(Led.GREEN)
        tone(int(1320), int(400))
        afficher('OUVERT', 'Bravo !')
        utime.sleep(2)
        steami_led.off(Led.GREEN)
        rang = 0
        afficher('Serrure', 'Fermée')
