"""Fiche I-Novmicro : faire clignoter une LED.

D'après la fiche Faire clignoter une LED du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Allume la LED bleue pendant 500 ms, l'éteint pendant 500 ms, et recommence. Boucle sans fin
(Ctrl-C pour arrêter) ; la LED est éteinte à l'arrêt.

Matériel : la LED bleue de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Led

DELAI = 500  # durée en millisecondes entre chaque changement d'état

led = Led()

try:
    while True:
        led.on(Led.BLUE)
        sleep_ms(DELAI)
        led.off(Led.BLUE)
        sleep_ms(DELAI)
finally:
    led.off()
