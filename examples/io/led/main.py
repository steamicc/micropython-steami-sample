"""IO : la LED bleue qui clignote.

Allume la LED bleue pendant 500 ms, l'éteint pendant 500 ms, et recommence. Boucle sans fin
(Ctrl-C pour arrêter).

Matériel : la LED bleue de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Led

led = Led()

while True:
    led.on(Led.BLUE)
    sleep_ms(500)
    led.off(Led.BLUE)
    sleep_ms(500)
