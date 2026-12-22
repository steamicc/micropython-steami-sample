"""Activité « LED et boutons », version en blocs Vittascience.

Même programme que `main.py` : A, B et MENU allument ou éteignent les LED rouge, verte et
bleue. Chaque appui sur un bouton change l'état d'une LED : A pour la rouge, B pour la verte,
MENU pour la bleue. Un appui est compté une fois, même s'il est tenu, et la console série
(`mpremote`) écrit une ligne par appui :
  A_BUTTON pressed
Les trois LED sont éteintes quand le programme s'arrête (Ctrl-C dans la console).

Il diffère de `main.py` :
  - la table `LIAISONS` et la boucle `for` sont remplacées par un test par bouton ;
  - les boutons et la LED gardent les noms `steami_buttons` et `steami_led` ;
  - la pause de 10 ms est écrite en dur, avec `utime.sleep_ms`.

Matériel : les boutons A, B et MENU et la LED RVB de la carte, sur toutes les révisions.
Aucun montage. Les LED sont allumées ou éteintes, sans variation d'intensité.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Buttons
from steami import Led
import utime

steami_buttons = Buttons()
steami_led = Led()

steami_buttons.begin()

try:
    while True:
        if steami_buttons.was_pressed('A'):
            print('A_BUTTON pressed')
            steami_led.toggle(Led.RED)
        if steami_buttons.was_pressed('B'):
            print('B_BUTTON pressed')
            steami_led.toggle(Led.GREEN)
        if steami_buttons.was_pressed('MENU'):
            print('MENU_BUTTON pressed')
            steami_led.toggle(Led.BLUE)
        utime.sleep_ms(10)
finally:
    steami_led.off()
