"""Fiche I-Novmicro : le jeu de pile ou face, version en blocs Vittascience.

D'après la fiche Découvrir les bases de MicroPython du wiki du LAB (I-Novmicro #2), CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : A pour rouge, B pour bleu, puis
la carte tire une couleur au hasard et la console écrit « Gagné ! » ou « Perdu ! ». Le tirage donne
un nombre, 1 pour rouge et 2 pour bleu. Les LED s'éteignent à l'arrêt (Ctrl-C).

Matériel : les boutons A et B et la LED de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Buttons
from steami import Led
import random
import utime

steami_led = Led()
steami_buttons = Buttons()


def montrer(couleur, duree_ms):
    if couleur == 'rouge':
        steami_led.on(Led.RED)
    else:
        steami_led.on(Led.BLUE)
    utime.sleep_ms(duree_ms)
    steami_led.off()


try:
    while True:
        print('Rouge (A) ou bleu (B) ?')
        bouton = ''
        while not (bouton == 'A' or bouton == 'B'):
            bouton = steami_buttons.wait_for_press()
        if bouton == 'A':
            choix = 'rouge'
        else:
            choix = 'bleu'
        montrer(choix, 500)
        utime.sleep_ms(500)
        if random.randint(1, 2) == 1:
            tirage = 'rouge'
        else:
            tirage = 'bleu'
        montrer(tirage, 1000)
        if choix == tirage:
            print('Gagné !')
        else:
            print('Perdu !')
        utime.sleep_ms(500)
finally:
    steami_led.off()
