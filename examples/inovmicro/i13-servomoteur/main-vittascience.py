"""Fiche I-Novmicro : animer avec un servomoteur, version en blocs Vittascience.

D'après la fiche Animer avec un servomoteur du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : le servo sur P10 (bloc servo,
50 Hz, impulsions de 0,6 ms à -90° à 2,5 ms à +90°) va de -90° à +90° avec une pause d'une
seconde à chaque bout, sans fin, et écrit chaque angle sur la console. À l'arrêt (Ctrl-C), il
revient au centre (0°) et y reste : contrairement à `main.py`, il ne relâche pas le servo, car
le bloc servo n'a pas de pendant pour couper le signal (`servo_p10.duty_u16(0)` reste un appel
générique pour py2vitta).

Le bloc servo borne l'angle reçu entre -90° et +90° : c'est le rôle de `min(max(angle, -90), 90)`.
Il écrit cette formule même quand l'angle est une constante, d'où `min(max(-90, -90), 90)`, qui
vaut simplement -90.

Matériel : un servomoteur (par exemple SG90) dont :
  fil de signal      sur P10
  fil d'alimentation sur une alimentation externe de 5 V (par exemple un boîtier de 4 piles AA)
  fil de masse       à la masse de l'alimentation, elle-même reliée au GND de la carte
Le connecteur de la carte ne fournit que du 3,3 V : le servo ne s'alimente pas dessus. La masse
commune est indispensable. Même montage sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

import machine
import utime

servo_p10 = machine.PWM(machine.Pin('P10'), freq=50, duty_u16=0)

try:
    while True:
        servo_p10.duty_u16(int((1550 + min(max(-90, -90), 90) * 950 / 90) * 65535 / 20000))
        print(str(-90))
        utime.sleep_ms(1000)
        servo_p10.duty_u16(int((1550 + min(max(90, -90), 90) * 950 / 90) * 65535 / 20000))
        print(str(90))
        utime.sleep_ms(1000)
finally:
    servo_p10.duty_u16(int((1550 + min(max(0, -90), 90) * 950 / 90) * 65535 / 20000))
    print(str(0))
    utime.sleep_ms(500)
