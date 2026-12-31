"""Fiche I-Novmicro : contrôler avec un potentiomètre.

D'après la fiche Contrôler avec un potentiomètre du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Règle la luminosité d'une LED externe avec un potentiomètre : la valeur lue sur P3 (0 à 65535)
devient directement le rapport cyclique d'un signal PWM de 1 kHz sur P10, mis à jour toutes les
20 ms. La valeur lue s'écrit aussi sur la console série (`mpremote`), cinq fois par seconde :
  32768
Boucle sans fin (Ctrl-C pour arrêter) ; la LED est éteinte à l'arrêt. Sans le montage, le
programme tourne sans erreur (une entrée libre donne une valeur qui flotte).

Matériel : un potentiomètre dont les extrémités sont reliées à 3V3 et à GND et dont le curseur
(la broche du milieu) va sur P3, et une LED en série avec une résistance de 330 ohms, entre P10
(anode) et GND (cathode), avec un adaptateur pour connecteur edge. Même montage sur toutes les
révisions. Ne jamais dépasser 3,3 V sur une broche.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from machine import ADC, PWM, Pin

PAUSE = 20  # millisecondes entre deux lectures
TOURS_PAR_AFFICHAGE = 10  # une ligne sur la console tous les 10 tours, soit toutes les 200 ms

potentiometre = ADC(Pin('P3'))
led = PWM(Pin('P10'), freq=1000, duty_u16=0)

tour = 0
try:
    while True:
        valeur = potentiometre.read_u16()  # 0 à 65535
        led.duty_u16(valeur)  # même échelle : transfert direct
        if tour % TOURS_PAR_AFFICHAGE == 0:
            print(valeur)
        tour += 1
        sleep_ms(PAUSE)
finally:
    led.duty_u16(0)
