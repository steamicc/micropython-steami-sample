"""Fiche I-Novmicro : mesurer la lumière ambiante, version en blocs Vittascience.

D'après la fiche Mesurer la lumière ambiante du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : lit la tension sur P3 (mise à
l'échelle de 0 à 65535), affiche la valeur toutes les 500 ms et allume la LED en vert au-dessus de
`SEUIL_CLAIR`, en rouge sinon. Sans montage, la valeur flotte sans erreur. La LED est éteinte à
l'arrêt (Ctrl-C).

Matériel : la LED RVB de la carte, un adaptateur pour le connecteur edge, une photorésistance entre
3V3 et P3 et une résistance de 10 kΩ entre P3 et GND. Ne jamais dépasser 3,3 V sur P3.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

import pyb
from steami import Led
import utime

p3 = pyb.ADC('P3')
steami_led = Led()

SEUIL_CLAIR = 30000

try:
    while True:
        part = p3.read() / 4095
        lumiere = int(part * 65535)
        print(str(lumiere))
        if lumiere > SEUIL_CLAIR:
            steami_led.off()
            steami_led.on(Led.GREEN)
        else:
            steami_led.off()
            steami_led.on(Led.RED)
        utime.sleep_ms(500)
finally:
    steami_led.off()
