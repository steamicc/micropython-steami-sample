"""Petit projet : un tir à la corde à deux.

Deux joueurs sur la même carte : l'un appuie sur A, l'autre sur B, le plus vite possible. Le nœud
de la corde avance d'un cran à chaque appui. Le premier qui l'amène de son côté a gagné ; MENU
relance.

`get_presses()` donne le nombre d'appuis depuis le dernier appel : aucun n'est perdu, même pendant
que l'écran se dessine.

Pour aller plus loin : donner un cran d'avance au joueur le plus lent.

Matériel : les boutons A, B et MENU, l'écran et le buzzer de la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Screen, tone
from steami_screen import BLUE, LIGHT, RED, WHITE

CRANS = 15  # appuis d'avance pour gagner

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
cx, cy = ecran.center
r = ecran.radius


def dessiner(noeud):
    """noeud va de -CRANS (gagné par A) à CRANS (gagné par B)."""
    x = cx + int(noeud * r * 6 / (10 * CRANS))
    ecran.clear()
    ecran.circle(cx - 3 * r // 4, cy, r // 8, RED, fill=True)
    ecran.circle(cx + 3 * r // 4, cy, r // 8, BLUE, fill=True)
    ecran.rect(cx - 6 * r // 10, cy - 2, 12 * r // 10, 4, LIGHT, fill=True)
    ecran.circle(x, cy, r // 12, WHITE, fill=True)
    ecran.text('A', at='W', color=WHITE)
    ecran.text('B', at='E', color=WHITE)


def compter_a_rebours():
    for texte in ('3', '2', '1'):
        ecran.clear()
        ecran.text(texte, scale=4)
        ecran.show()
        tone(440, 100)
        sleep_ms(700)
    tone(880, 300)
    boutons.get_presses('A')  # oublier les appuis faits trop tôt
    boutons.get_presses('B')


while True:
    compter_a_rebours()
    noeud = 0
    while abs(noeud) < CRANS:
        noeud += boutons.get_presses('B') - boutons.get_presses('A')
        noeud = min(max(noeud, -CRANS), CRANS)
        dessiner(noeud)
        ecran.show()

    gagnant = 'A' if noeud < 0 else 'B'
    print('Gagné par', gagnant)
    tone(1320, 500)
    dessiner(noeud)
    ecran.title(gagnant + ' gagne !', color=RED if gagnant == 'A' else BLUE)
    ecran.subtitle('MENU : rejouer')
    ecran.show()
    boutons.was_pressed('MENU')
    while not boutons.was_pressed('MENU'):
        sleep_ms(50)
