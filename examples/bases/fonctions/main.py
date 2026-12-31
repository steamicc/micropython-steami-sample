"""Bases de Python : les fonctions.

Range des lignes sous un nom, `clignoter`, pour les réutiliser. Les paramètres changent ce que la
fonction fait : la couleur, puis le nombre de fois, qui vaut 3 quand on ne le donne pas.

Pour aller plus loin : ajouter un troisième paramètre, la durée.

Matériel : la LED de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Led

led = Led()


def clignoter(couleur, fois=3):
    for i in range(fois):
        led.on(couleur)
        sleep_ms(200)
        led.off(couleur)
        sleep_ms(200)


clignoter(Led.RED)
clignoter(Led.GREEN, 5)
clignoter(Led.BLUE, fois=1)
print('Fini')
