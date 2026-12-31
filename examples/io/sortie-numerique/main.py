"""IO : sortie numérique.

Fait clignoter 10 fois une LED branchée sur la broche P0 : 250 ms allumée, 250 ms éteinte, puis
le programme se termine, la broche à 0.

Matériel : une LED en série avec une résistance de 220 ohms, entre P0 (anode) et GND
(cathode). Même montage sur toutes les révisions.

La broche est une sortie numérique : `on()` la met à 3,3 V, `off()` à 0 V.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from machine import Pin

led = Pin('P0', Pin.OUT)

try:
    for _ in range(10):
        led.on()
        sleep_ms(250)
        led.off()
        sleep_ms(250)
finally:
    led.off()
