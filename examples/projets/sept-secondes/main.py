"""Petit projet : sept secondes, pile.

Appuyer sur A, compter sept secondes dans sa tête, puis appuyer de nouveau. L'écran montre le temps
réel, et le record : le plus petit écart avec sept secondes. La console donne l'écart de chaque
essai. Pendant l'attente, rien ne donne l'heure.

`ticks_ms()` compte les millisecondes depuis le démarrage. La différence entre deux lectures, avec
`ticks_diff()`, donne une durée.

Pour aller plus loin : jouer sur dix essais et calculer l'écart moyen, ou changer `CIBLE_MS`.

Matériel : le bouton A et l'écran de la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen
from steami_screen import GREEN, RED, YELLOW

CIBLE_MS = 7000

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()


def attendre_a():
    while not boutons.was_pressed('A'):
        sleep_ms(5)


record = None
ecran.clear()
ecran.title('7 secondes')
ecran.text('A : partir')
ecran.show()

while True:
    attendre_a()
    debut = ticks_ms()
    ecran.clear()
    ecran.text('Compte...', color=YELLOW)
    ecran.subtitle('A : stop')
    ecran.show()

    attendre_a()
    duree = ticks_diff(ticks_ms(), debut)
    ecart = abs(duree - CIBLE_MS)
    if record is None or ecart < record:
        record = ecart
    print('Temps : {:.2f} s, écart : {:.2f} s'.format(duree / 1000, ecart / 1000))

    if ecart < 5:  # l'écart s'affiche 0.00
        titre = 'Pile !'
    elif duree < CIBLE_MS:
        titre = 'Trop court'
    else:
        titre = 'Trop long'
    ecran.clear()
    ecran.title(titre)
    ecran.text('{:.2f} s'.format(duree / 1000), color=GREEN if ecart < 300 else RED, scale=2)
    ecran.subtitle('Record {:.2f} s'.format(record / 1000), 'A : rejouer')
    ecran.show()
