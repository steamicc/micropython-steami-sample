"""D-PAD : le jeu de Simon.

Un jeu de mémoire : regarder la séquence écrite sur la console série (`mpremote`), puis la
refaire avec le D-PAD. La séquence s'allonge d'une direction à chaque manche, et le jeu
s'arrête à la première erreur :
  Séquence :
    UP
    LEFT

  À répéter :
Chaque direction de la séquence reste affichée 500 ms. Le score est le nombre de séquences
refaites sans erreur, écrit à la fin de la partie ; le programme se termine alors.

Matériel : le D-PAD de la carte (expandeur MCP23009E sur le bus I2C interne, `0x20`), sur toutes
les révisions. Aucun montage. Si l'expandeur ne répond pas, le programme l'écrit et s'arrête.

`Buttons` lit le D-PAD de la couche steami, avec un anti-rebond de 20 ms.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import getrandbits
from time import sleep_ms

from steami import Buttons

boutons = Buttons()
if not boutons.begin():
    print('D-PAD absent :', boutons.error())  # un SystemExit n'afficherait rien
    raise SystemExit

NOMS = ['UP', 'DOWN', 'LEFT', 'RIGHT']
sequence = []


def attendre_relachement():
    while True:
        relache = True
        for nom in NOMS:
            if boutons.is_pressed(nom):
                relache = False
                break
        if relache:
            return
        sleep_ms(20)


def attendre_bouton():
    # Rend le nom du bouton, une fois relâché.
    attendre_relachement()
    while True:
        for nom in NOMS:
            if boutons.is_pressed(nom):
                while boutons.is_pressed(nom):
                    sleep_ms(20)
                return nom
        sleep_ms(20)


print('=================================')
print('Jeu de Simon')
print('=================================\n')
print('Refaire la séquence avec le D-PAD.\n')

score = 0

while True:
    sequence.append(NOMS[getrandbits(8) % len(NOMS)])

    print('Séquence :')
    for element in sequence:
        print(' ', element)
        sleep_ms(500)

    print('\nÀ répéter :')
    reussi = True

    for attendu in sequence:
        recu = attendre_bouton()
        print('Appui :', recu)
        if recu != attendu:
            reussi = False
            break

    if not reussi:
        print('\nMauvaise séquence !')
        print('Score final :', score)
        break

    score += 1
    print('Correct ! Score :', score)
    print('-' * 30)
    sleep_ms(800)
