"""Petit projet : quel matériau arrête le mieux le bruit ?, version en blocs.

Écrit comme les blocs le régénèrent. A mesure le bruit sans rien, B avec un matériau autour de la
source : une barre montre combien de décibels il a retirés. L'écran garde les six dernières barres.
Sans la barre jaune ou verte de `main.py`, qui montre le meilleur. `niveau > 0` est faux quand le
microphone ne répond pas.

Matériel : le microphone, l'écran et les boutons A et B de la carte, une source de bruit et des
matériaux. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Buttons
from steami import Microphone
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()
steami_microphone = Microphone()


def mesurer(titre):
    steami_screen.clear()
    steami_screen.title(str(titre))
    steami_screen.text('Chut...', at='CENTER')
    steami_screen.show()
    utime.sleep_ms(500)
    somme = 0
    for count in range(60):
        somme = somme + steami_microphone.read()
        utime.sleep_ms(50)
    return somme / 60


def signaler_panne():
    print('Le microphone ne répond pas')
    steami_screen.clear()
    steami_screen.text('Pas de mesure', at='CENTER')
    steami_screen.show()


def afficher(reference, ecarts, numero):
    steami_screen.clear()
    steami_screen.title('Réf. ' + str(round(reference)) + ' dB')
    steami_screen.line(
        steami_screen.u(28),
        steami_screen.u(88),
        steami_screen.u(100),
        steami_screen.u(88),
        color=(153, 153, 153),
    )
    x = 28
    for ecart in ecarts:
        hauteur = 1.5 * max([0, min([ecart, 30])])
        steami_screen.rect(
            steami_screen.u(x + 1),
            steami_screen.u(88 - hauteur),
            steami_screen.u(10),
            steami_screen.u(hauteur),
            color=(119, 255, 119),
            fill=True,
        )
        x = x + 12
    if len(ecarts) == 0:
        steami_screen.subtitle('B : avec isolant')
    else:
        steami_screen.subtitle('No ' + str(numero) + ' : ' + str(0 - round(ecarts[-1])) + ' dB')
    steami_screen.show()


reference = 0
ecarts = []
numero = 0
steami_screen.clear()
steami_screen.title('Isolant')
steami_screen.text('A : sans rien', at='CENTER')
steami_screen.show()
while True:
    if steami_buttons.was_pressed('A'):
        niveau = mesurer('Sans rien')
        if niveau > 0:
            reference = niveau
            ecarts = []
            numero = 0
            print('Référence : ' + str(round(reference, 1)) + ' dB')
            afficher(reference, ecarts, numero)
        else:
            signaler_panne()
    if steami_buttons.was_pressed('B') and reference > 0:
        niveau = mesurer('Avec isolant')
        if niveau > 0:
            ecarts.append(reference - niveau)
            if len(ecarts) > 6:
                ecarts.pop(0)
            numero = numero + 1
            print('Écart : ' + str(round(ecarts[-1], 1)) + ' dB')
            afficher(reference, ecarts, numero)
        else:
            signaler_panne()
    utime.sleep_ms(50)
