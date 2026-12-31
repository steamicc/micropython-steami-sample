"""Fiche I-Novmicro : contrôler avec un potentiomètre, version en blocs Vittascience.

D'après la fiche Contrôler avec un potentiomètre du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : la valeur lue sur P3 règle la
luminosité d'une LED sur P10 (bloc PWM en pourcentage, signal de 1 kHz), toutes les 20 ms, et
s'écrit sur la console série cinq fois par seconde, ramenée à l'échelle de 0 à 65535 de
`main.py` (la lecture des blocs est sur 12 bits, 0 à 4095). La LED est éteinte à l'arrêt
(Ctrl-C). Sans le montage, le programme tourne sans erreur.

Le bloc qui choisit la fréquence du signal fixe aussi un rapport cyclique de 50 % (32768 sur
65535) : la LED s'allume à moitié pendant un instant, avant la première lecture du potentiomètre.

Matériel : un potentiomètre dont les extrémités sont reliées à 3V3 et à GND et dont le curseur
va sur P3, et une LED en série avec une résistance de 330 ohms, entre P10 (anode) et GND
(cathode), avec un adaptateur pour connecteur edge. Même montage sur toutes les révisions. Ne
jamais dépasser 3,3 V sur une broche.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

import machine
import pyb
import utime

pwm_p10 = machine.PWM(machine.Pin('P10'), freq=100, duty_u16=0)
p3 = pyb.ADC('P3')

pwm_p10.freq(int(1000))
pwm_p10.duty_u16(32768)

tour = 0
try:
    while True:
        valeur = p3.read()
        part = valeur / 4095
        pwm_p10.duty_u16(int(min(max(part * 100, 0), 100) * 65535 / 100))
        if tour % 10 == 0:
            print(str(int(part * 65535)))
        tour = tour + 1
        utime.sleep_ms(20)
finally:
    pwm_p10.duty_u16(0)
