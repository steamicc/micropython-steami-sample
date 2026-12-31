"""Entrées-sorties : lire les boutons (programme en blocs Vittascience).

Chaque bouton allume une couleur de la LED tant qu'il est appuyé : A en rouge, B en vert, MENU
en bleu. La LED s'éteint au relâchement. Sans fin.

Matériel : les boutons A, B et MENU et la LED RVB de la carte. Aucun montage.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Buttons
from steami import Led

steami_buttons = Buttons()
steami_led = Led()

while True:
    if steami_buttons.is_pressed('A'):
        steami_led.on(Led.RED)
    else:
        steami_led.off(Led.RED)
    if steami_buttons.is_pressed('B'):
        steami_led.on(Led.GREEN)
    else:
        steami_led.off(Led.GREEN)
    if steami_buttons.is_pressed('MENU'):
        steami_led.on(Led.BLUE)
    else:
        steami_led.off(Led.BLUE)
