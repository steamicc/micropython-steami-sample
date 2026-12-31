"""Bases de Python : compter en binaire.

Montre un nombre de 0 à 255 sur huit ronds, un par bit : plein pour 1, vide pour 0. La croix
change le nombre : haut et bas de 1, droite et gauche de 16.

`nombre >> bit` décale les bits vers la droite, et `& 1` garde le dernier : c'est ainsi que le
programme lit chaque bit. `bin()` donne le même résultat en texte.

Pour aller plus loin : compter tout seul, une fois par seconde.

Matériel : la croix et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Screen
from steami_screen import GRAY, YELLOW

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

nombre = 5

while True:
    if boutons.was_pressed('UP'):
        nombre += 1
    if boutons.was_pressed('DOWN'):
        nombre -= 1
    if boutons.was_pressed('RIGHT'):
        nombre += 16
    if boutons.was_pressed('LEFT'):
        nombre -= 16
    nombre = nombre % 256

    cx, cy = ecran.center
    pas = ecran.width // 10
    ecran.clear()
    ecran.title('Binaire')
    for bit in range(8):
        x = cx + int((3.5 - bit) * pas)
        if (nombre >> bit) & 1:
            ecran.circle(x, cy, pas // 3, YELLOW, fill=True)
        else:
            ecran.circle(x, cy, pas // 3, GRAY)
    ecran.subtitle(str(nombre))
    ecran.show()
    sleep_ms(50)
