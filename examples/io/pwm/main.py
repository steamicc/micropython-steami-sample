"""IO : sortie PWM.

Fait s'allumer puis s'éteindre peu à peu, 3 fois, une LED branchée sur la broche P10, en
faisant varier le rapport cyclique d'un signal PWM de 1 kHz (16 niveaux de 4096, un pas toutes
les 30 ms). Puis le programme se termine ; le signal est arrêté aussi en cas d'interruption
(Ctrl-C).

Matériel : une LED en série avec une résistance de 220 ohms, entre P10 (anode) et GND
(cathode), avec un adaptateur pour connecteur edge. Même montage sur toutes les révisions.

`duty_u16()` règle le rapport cyclique de 0 (éteinte) à 65535 (allumée à fond).

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from machine import PWM, Pin

led = PWM(Pin('P10'), freq=1000, duty_u16=0)

try:
    for _ in range(3):
        for niveau in range(0, 65536, 4096):  # la LED s'allume peu à peu
            led.duty_u16(niveau)
            sleep_ms(30)
        for niveau in range(65535, -1, -4096):  # puis s'éteint peu à peu
            led.duty_u16(niveau)
            sleep_ms(30)
finally:
    led.deinit()
