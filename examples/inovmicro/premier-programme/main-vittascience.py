"""Fiches I-Novmicro : premier programme, des LED et des boutons, version en blocs Vittascience.

Premier programme commun aux fiches Thonny, VS Code et Vittascience du wiki du LAB
(I-Novmicro #2), CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : A allume la LED rouge, B la
verte, les deux ensemble la bleue. Les LED s'éteignent à l'arrêt (Ctrl-C).

Matériel : les boutons A et B et la LED de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Buttons
from steami import Led
import utime

steami_led = Led()
steami_buttons = Buttons()

try:
    while True:
        a = steami_buttons.is_pressed('A')
        b = steami_buttons.is_pressed('B')
        steami_led.off()
        if a and b:
            steami_led.on(Led.BLUE)
        elif a:
            steami_led.on(Led.RED)
        elif b:
            steami_led.on(Led.GREEN)
        utime.sleep_ms(20)
finally:
    steami_led.off()
