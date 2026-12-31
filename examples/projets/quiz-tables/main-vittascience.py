"""Petit projet : un quiz des tables de multiplication, version en blocs.

Dix multiplications, deux réponses : A choisit celle de gauche, B celle de droite. Le score s'affiche à
la fin. Plus simple que `main.py`, qui limite aussi le temps de réponse et joue un son.

Matériel : les boutons A et B et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import random
from steami import Buttons
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()


def poser(question, gauche, droite):
    steami_screen.clear()
    steami_screen.title(str(question))
    steami_screen.text('A : ' + str(gauche), at='W')
    steami_screen.text('B : ' + str(droite), at='E')
    steami_screen.show()
    return steami_buttons.wait_for_press()


score = 0
for count in range(10):
    a = random.randint(2, 9)
    b = random.randint(2, 9)
    produit = a * b
    erreur = produit + random.choice([-1, 1]) * random.choice([a, b])
    bonne = random.choice(['A', 'B'])
    if bonne == 'A':
        reponse = poser(str(a) + ' x ' + str(b), produit, erreur)
    else:
        reponse = poser(str(a) + ' x ' + str(b), erreur, produit)
    steami_screen.clear()
    if reponse == bonne:
        score = score + 1
        steami_screen.title('Juste !')
    else:
        steami_screen.title('Non')
    steami_screen.value(produit, unit='')
    steami_screen.show()
    utime.sleep_ms(1500)
print('Score : ' + str(score) + ' sur 10')
steami_screen.clear()
steami_screen.title('Score')
steami_screen.value(score, unit='sur 10')
steami_screen.show()
