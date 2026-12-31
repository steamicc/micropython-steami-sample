"""Bases de Python : vrai ou faux.

Un interrupteur : chaque appui sur A allume la LED si elle est éteinte, l'éteint si elle est
allumée. La variable `allumee` ne vaut que `True` (vrai) ou `False` (faux), et `not` donne le
contraire.

Pour aller plus loin : ajouter le bouton B, qui éteint toujours la LED.

Matériel : le bouton A et la LED de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Led

boutons = Buttons()
boutons.begin()
led = Led()

allumee = False

while True:
    if boutons.was_pressed('A'):
        allumee = not allumee
        print('Allumée :', allumee)
    if allumee:
        led.on(Led.GREEN)
    else:
        led.off(Led.GREEN)
    sleep_ms(50)
