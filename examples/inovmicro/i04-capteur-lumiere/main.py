"""Fiche I-Novmicro : mesurer la lumière ambiante.

D'après la fiche Mesurer la lumière ambiante du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Mesure la luminosité sur la broche P3 grâce à un pont diviseur (photorésistance et résistance de
10 kΩ) : plus il y a de lumière, plus la valeur lue (de 0 à 65535) est grande. La valeur s'écrit
sur la console à chaque tour (toutes les 500 ms). La LED RVB de la carte s'allume en vert si la
valeur dépasse `SEUIL_CLAIR`, en rouge sinon ; ce seuil est à régler selon l'éclairage de la pièce.
Sans le montage branché, la valeur flotte sans provoquer d'erreur. La LED est éteinte à l'arrêt
(Ctrl-C dans la console).

Matériel : la LED RVB de la carte, un adaptateur pour le connecteur edge, une photorésistance entre
3V3 et P3 et une résistance de 10 kΩ entre P3 et GND. Ne jamais dépasser 3,3 V sur P3.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from machine import ADC, Pin
from steami import Led

# Seuil de luminosité (0 à 65535), à régler selon l'éclairage de la pièce.
SEUIL_CLAIR = 30000
PAUSE_MS = 500

capteur = ADC(Pin('P3'))
leds = Led()

try:
    while True:
        lumiere = capteur.read_u16()
        print(lumiere)

        if lumiere > SEUIL_CLAIR:
            leds.off()
            leds.on(Led.GREEN)
        else:
            leds.off()
            leds.on(Led.RED)

        sleep_ms(PAUSE_MS)
finally:
    leds.off()
