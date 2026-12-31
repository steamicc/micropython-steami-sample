"""IO : entrée analogique.

Lit 20 fois, toutes les 500 ms, la tension de la broche P2 et écrit sur la console série
(`mpremote`) la valeur brute (0 à 65535) et la tension en volts :
  32768  1.65 V
Puis le programme se termine.

Matériel : une tension entre 0 et 3,3 V sur la broche P2, par exemple le curseur d'un
potentiomètre dont les extrémités sont reliées à 3V3 et à GND. Même montage sur toutes les
révisions. Ne jamais dépasser 3,3 V sur une broche.

`read_u16()` rend un entier de 16 bits, ramené à la tension par une règle de trois sur 3,3 V.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from machine import ADC, Pin

capteur = ADC(Pin('P2'))

for _ in range(20):
    brut = capteur.read_u16()
    print('{:5d}  {:.2f} V'.format(brut, brut * 3.3 / 65535))
    sleep_ms(500)
