"""Servo : balayage, version en blocs Vittascience.

Le programme de la page Blocs du wiki. Comme `main.py`, il balaie un servomoteur de -90° à +90°
par pas de 10° (0,3 s entre deux angles), revient à -90°, puis le ramène au centre (0°), et écrit
chaque angle dans la console. Il diffère de `main.py` sur trois points : le signal est sur P10
(une broche PWM, le Timer 16, à 50 Hz), le bloc donne des impulsions de 0,6 ms à -90° à
2,5 ms à +90° (1 à 2 ms dans `main.py`), et le servo n'est pas relâché à la fin.

Câblage : signal sur P10, alimentation 5 V externe (le connecteur de la carte ne fournit que du
3,3 V), masses reliées. Même programme sur toutes les révisions.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

import machine
import utime

servo_p10 = machine.PWM(machine.Pin('P10'), freq=50, duty_u16=0)

for angle in range(-90, 91, 10):
    servo_p10.duty_u16(int((1550 + min(max(angle, -90), 90) * 950 / 90) * 65535 / 20000))
    print(str(angle))
    utime.sleep(0.3)
for angle in range(90, -91, -10):
    servo_p10.duty_u16(int((1550 + min(max(angle, -90), 90) * 950 / 90) * 65535 / 20000))
    print(str(angle))
    utime.sleep(0.3)
servo_p10.duty_u16(int((1550 + min(max(0, -90), 90) * 950 / 90) * 65535 / 20000))
