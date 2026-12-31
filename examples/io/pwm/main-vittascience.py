"""IO : sortie PWM, version en blocs Vittascience.

Fait s'allumer puis s'éteindre peu à peu, 3 fois, une LED branchée sur la broche P10, en
faisant varier le rapport cyclique d'un signal PWM par pas de 6,25 % (16 pas, un toutes les
30 ms), puis éteint la LED. Le programme se termine ensuite.

C'est le programme en blocs de la page IO du wiki, écrit comme les blocs le régénèrent : le bloc
PWM règle le rapport cyclique en pourcentage, sur un signal de 100 Hz. `main.py` est la version
complète (signal de 1 kHz, niveaux de `duty_u16()`, signal arrêté aussi en cas de Ctrl-C).

Matériel : une LED en série avec une résistance de 220 ohms, entre P10 (anode) et GND
(cathode), avec un adaptateur pour connecteur edge. Même montage sur toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

import machine
import utime

pwm_p10 = machine.PWM(machine.Pin('P10'), freq=100, duty_u16=0)

for count in range(3):
    for niveau in range(0, 16, 1):
        pwm_p10.duty_u16(int(min(max(niveau * 6.25, 0), 100) * 65535 / 100))
        utime.sleep_ms(30)
    for niveau in range(16, 0, -1):
        pwm_p10.duty_u16(int(min(max(niveau * 6.25, 0), 100) * 65535 / 100))
        utime.sleep_ms(30)
pwm_p10.duty_u16(0)
