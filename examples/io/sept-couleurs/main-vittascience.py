"""IO : les sept couleurs de la LED, version en blocs.

Allume la LED RVB de la carte dans sept couleurs, 0,8 s chacune : rouge, vert, bleu, jaune,
cyan, magenta et blanc, puis l'éteint. Le nom de la couleur s'écrit sur la console série
(`mpremote`). Contrairement à `main.py`, les canaux passent par les blocs LED de la carte
(`Led.on()`, `Led.off()`) et non par les broches `LED_RED`, `LED_GREEN` et `LED_BLUE`, et la LED
n'est pas éteinte en cas d'interruption (Ctrl-C).

Matériel : la LED RVB de la carte, sur toutes les révisions. Aucun montage. Une LED allumée
longtemps est très lumineuse : ne pas prolonger l'essai.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Led

led = Led()

print('rouge')
led.on(Led.RED)
sleep_ms(800)
led.off(Led.RED)
print('vert')
led.on(Led.GREEN)
sleep_ms(800)
led.off(Led.GREEN)
print('bleu')
led.on(Led.BLUE)
sleep_ms(800)
led.off(Led.BLUE)
print('jaune')
led.on(Led.RED)
led.on(Led.GREEN)
sleep_ms(800)
led.off(Led.RED)
led.off(Led.GREEN)
print('cyan')
led.on(Led.GREEN)
led.on(Led.BLUE)
sleep_ms(800)
led.off(Led.GREEN)
led.off(Led.BLUE)
print('magenta')
led.on(Led.RED)
led.on(Led.BLUE)
sleep_ms(800)
led.off(Led.RED)
led.off(Led.BLUE)
print('blanc')
led.on(Led.RED)
led.on(Led.GREEN)
led.on(Led.BLUE)
sleep_ms(800)
led.off(Led.RED)
led.off(Led.GREEN)
led.off(Led.BLUE)
