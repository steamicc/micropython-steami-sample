"""Bases de Python : les variables.

Compte des appuis : A ajoute 1, B retire 1, MENU remet à zéro. La variable `compte` garde le
nombre d'un tour de boucle à l'autre.

Pour aller plus loin : faire avancer le compteur de 10 en 10, ou l'empêcher de passer sous zéro.

Matériel : les boutons et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Screen

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

compte = 0

while True:
    if boutons.was_pressed('A'):
        compte += 1
    if boutons.was_pressed('B'):
        compte -= 1
    if boutons.was_pressed('MENU'):
        compte = 0

    ecran.clear()
    ecran.title('Compteur')
    ecran.value(compte)
    ecran.subtitle('A +1   B -1')
    ecran.show()
    sleep_ms(50)
