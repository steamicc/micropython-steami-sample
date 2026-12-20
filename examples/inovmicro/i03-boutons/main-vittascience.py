"""Fiche I-Novmicro : utiliser des boutons-poussoirs, version en blocs Vittascience.

D'après la fiche Utiliser des boutons-poussoirs du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : le premier des boutons A et B
appuyé allume sa LED (A : rouge, B : bleue) ; l'autre bouton est alors sans effet. Les LED
s'éteignent quand les deux boutons sont relâchés, et à l'arrêt (Ctrl-C).

Matériel : les boutons A et B et la LED RVB de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Buttons
from steami import Led
import utime

steami_buttons = Buttons()
steami_led = Led()

tour_libre = True
try:
    while True:
        a_actif = steami_buttons.is_pressed('A')
        b_actif = steami_buttons.is_pressed('B')
        if not a_actif and not b_actif:
            steami_led.off(Led.RED)
            steami_led.off(Led.BLUE)
            tour_libre = True
        elif tour_libre and a_actif:
            steami_led.on(Led.RED)
            tour_libre = False
        elif tour_libre and b_actif:
            steami_led.on(Led.BLUE)
            tour_libre = False
        utime.sleep_ms(20)
finally:
    steami_led.off()
