"""Petit projet : pierre, feuille, ciseaux, version en blocs.

Écrit comme les blocs le régénèrent. Se joue contre la carte : gauche pour pierre, haut pour
feuille, droite pour ciseaux. Sans le mode à deux cartes de `main.py`.

Matériel : la croix, l'écran et le buzzer de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import random
from steami import Buttons
from steami import Screen
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()


def inviter():
    steami_screen.clear()
    steami_screen.title('À toi')
    steami_screen.text('Feuille', at='CENTER')
    steami_screen.text('Pierre', at='W')
    steami_screen.text('Ciseaux', at='E')
    steami_screen.subtitle(str(mes_points) + ' - ' + str(ses_points))
    steami_screen.show()


noms = ['Pierre', 'Feuille', 'Ciseaux']
mes_points = 0
ses_points = 0
while True:
    inviter()
    bouton = steami_buttons.wait_for_press()
    moi = -1
    if bouton == 'LEFT':
        moi = 0
    elif bouton == 'UP':
        moi = 1
    elif bouton == 'RIGHT':
        moi = 2
    if moi >= 0:
        autre = random.randint(0, 2)
        ecart = (moi - autre) % 3
        steami_screen.clear()
        steami_screen.title(str(noms[int(autre)]))
        if ecart == 0:
            steami_screen.value('Égalité', unit='', color=(255, 255, 85))
            tone(int(440), int(200))
        elif ecart == 1:
            mes_points = mes_points + 1
            steami_screen.value('Gagné !', unit='', color=(119, 255, 119))
            tone(int(880), int(300))
        else:
            ses_points = ses_points + 1
            steami_screen.value('Perdu', unit='', color=(255, 85, 85))
            tone(int(200), int(400))
        steami_screen.subtitle(str(mes_points) + ' - ' + str(ses_points))
        steami_screen.show()
        print(str(noms[int(moi)]) + ' contre ' + str(noms[int(autre)]))
        utime.sleep(2)
