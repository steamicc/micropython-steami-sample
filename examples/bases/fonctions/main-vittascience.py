"""Bases de Python : les fonctions, version en blocs.

Même programme que `main.py`, écrit comme les blocs le régénèrent : une fonction fait clignoter la LED
dans une couleur, un certain nombre de fois. Les blocs n'ont pas de valeur par défaut : chaque appel
donne les deux paramètres.

Matériel : la LED de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Led
import utime

steami_led = Led()


def clignoter(couleur, fois):
    for i in range(fois):
        steami_led.on(couleur)
        utime.sleep_ms(200)
        steami_led.off(couleur)
        utime.sleep_ms(200)


clignoter(Led.RED, 3)
clignoter(Led.GREEN, 5)
clignoter(Led.BLUE, 1)
print('Fini')
