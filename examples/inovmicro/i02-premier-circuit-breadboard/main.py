"""Fiche I-Novmicro : construire un premier circuit sur breadboard.

D'après la fiche Construire un premier circuit sur breadboard du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Allume chacune des trois LED externes à tour de rôle pendant une seconde (rouge, orange, verte),
puis recommence. Boucle sans fin (Ctrl-C pour arrêter) ; les trois LED sont éteintes à l'arrêt.
Sans le montage, le programme tourne sans rien allumer et sans erreur.

Matériel : une breadboard, trois LED (rouge, orange, verte), chacune en série avec une résistance
de 330 ohms (anode côté broche, cathode côté GND), et des fils de connexion, sur le connecteur
edge (adaptateur edge breakout) :
  LED rouge    P6
  LED orange   P7
  LED verte    P8
  Masse        GND de la carte, reliée à la cathode de chaque LED
Même montage sur toutes les révisions. La sortie fournit 3,3 V : ne jamais brancher une LED sans
résistance.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from machine import Pin

DELAI = 1000  # durée en millisecondes pendant laquelle chaque LED reste allumée

leds = [Pin('P6', Pin.OUT), Pin('P7', Pin.OUT), Pin('P8', Pin.OUT)]

try:
    while True:
        for led in leds:
            led.on()
            sleep_ms(DELAI)
            led.off()
finally:
    for led in leds:
        led.off()
