"""Entrées-sorties : clignoter la LED en trois couleurs (programme en blocs Vittascience).

Allume tour à tour la LED rouge, verte puis bleue, 500 ms chacune, et écrit la couleur dans la
console, sans fin.

Matériel : la LED RVB de la carte. Aucun montage.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Led
import utime

steami_led = Led()

while True:
    steami_led.on(Led.RED)
    print('Rouge')
    utime.sleep_ms(500)
    steami_led.off(Led.RED)
    steami_led.on(Led.GREEN)
    print('Vert')
    utime.sleep_ms(500)
    steami_led.off(Led.GREEN)
    steami_led.on(Led.BLUE)
    print('Bleu')
    utime.sleep_ms(500)
    steami_led.off(Led.BLUE)
