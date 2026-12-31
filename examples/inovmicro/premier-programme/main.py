"""Fiches I-Novmicro : premier programme, des LED et des boutons.

Premier programme commun aux fiches Thonny, VS Code et Vittascience du wiki du LAB
(I-Novmicro #2), CC BY-SA 4.0.

Le bouton A allume la LED rouge, le bouton B la LED verte, les deux ensemble la LED bleue. Sans
bouton appuyé, tout est éteint. Les LED s'éteignent à l'arrêt (Ctrl-C dans la console).

Matériel : les boutons A et B et la LED de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Led

PAUSE_MS = 20

leds = Led()
boutons = Buttons()
boutons.begin()

try:
    while True:
        a = boutons.is_pressed('A')
        b = boutons.is_pressed('B')

        leds.off()
        if a and b:
            leds.on(Led.BLUE)
        elif a:
            leds.on(Led.RED)
        elif b:
            leds.on(Led.GREEN)

        sleep_ms(PAUSE_MS)
finally:
    leds.off()
