"""Compteur de tapes : version en blocs, la LED verte change à chaque appui sur A.

Écrit le titre « Appuyer sur A » à l'écran, puis, à chaque appui sur le bouton A, inverse l'état
de la LED verte et écrit sur la console série (`mpremote`) le nombre d'appuis depuis la
question précédente. Contrairement à `main.py`, ce programme ne compte pas pendant 20 s et
n'utilise que le bouton A. Boucle sans fin (Ctrl-C pour arrêter).

Matériel : écran, bouton A et LED verte de la carte, aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Led, Screen

ecran = Screen()
ecran.begin()
boutons = Buttons()
led = Led()

ecran.clear()
ecran.title('Appuyer sur A')
ecran.show()

while True:
    if boutons.was_pressed('A'):
        led.toggle(Led.GREEN)
        print(str(boutons.get_presses('A')))
    sleep_ms(50)
