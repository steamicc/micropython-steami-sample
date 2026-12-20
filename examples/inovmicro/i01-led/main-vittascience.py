"""Fiche I-Novmicro : faire clignoter une LED, version en blocs Vittascience.

D'après la fiche Faire clignoter une LED du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : la LED bleue est allumée
500 ms, éteinte 500 ms, sans fin. La LED est éteinte à l'arrêt (Ctrl-C).

Matériel : la LED bleue de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Led
import utime

steami_led = Led()

delai = 500
try:
    while True:
        steami_led.on(Led.BLUE)
        utime.sleep_ms(delai)
        steami_led.off(Led.BLUE)
        utime.sleep_ms(delai)
finally:
    steami_led.off()
