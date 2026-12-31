"""Activité « Allumer les LED une fois » : les trois LED de la carte, l'une après l'autre.

Allume la LED bleue, puis la rouge, puis la verte, une demi-seconde chacune, une seule
fois. Les trois LED sont éteintes à la fin, même si le programme est interrompu (Ctrl-C
avec `mpremote`). Relancer le programme, ou appuyer sur RESET, pour rejouer la séquence.
Le programme led-blink fait la même chose en boucle, avec l'écran.

Matériel : la LED RVB de la carte (trois LED, une par couleur, allumées ou éteintes sans
variation d'intensité), sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Led

DUREE_S = 0.5  # temps d'allumage de chaque LED

leds = Led()


def allumer(couleur):
    leds.on(couleur)
    sleep(DUREE_S)
    leds.off(couleur)


try:
    allumer(Led.BLUE)
    allumer(Led.RED)
    allumer(Led.GREEN)
finally:
    leds.off()  # les trois, même après une interruption
