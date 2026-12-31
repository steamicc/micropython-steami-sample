"""Fiche I-Novmicro : construire un premier circuit sur breadboard, version en blocs Vittascience.

D'après la fiche Construire un premier circuit sur breadboard du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : chacune des trois LED
externes (rouge, orange, verte) est allumée une seconde à tour de rôle, sans fin. Les trois LED
sont éteintes à l'arrêt (Ctrl-C). Sans le montage, le programme tourne sans erreur.

Matériel : une breadboard, trois LED (rouge, orange, verte), chacune en série avec une résistance
de 330 ohms (anode côté broche, cathode côté GND), sur le connecteur edge (adaptateur edge
breakout) :
  LED rouge    P6
  LED orange   P7
  LED verte    P8
  Masse        GND de la carte, reliée à la cathode de chaque LED
Même montage sur toutes les révisions. Ne jamais brancher une LED sans résistance.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

import machine
import utime

p6 = machine.Pin('P6', machine.Pin.OUT)
p7 = machine.Pin('P7', machine.Pin.OUT)
p8 = machine.Pin('P8', machine.Pin.OUT)

try:
    while True:
        p6.on()
        utime.sleep_ms(1000)
        p6.off()
        p7.on()
        utime.sleep_ms(1000)
        p7.off()
        p8.on()
        utime.sleep_ms(1000)
        p8.off()
finally:
    p6.off()
    p7.off()
    p8.off()
