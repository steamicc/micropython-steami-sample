"""Avancé : timer.

Un `machine.Timer` logiciel appelle une fonction toutes les 250 ms : elle inverse la LED verte de
la carte pendant que le programme principal attend 3 secondes. Le timer est ensuite arrêté, la LED
éteinte, et le programme affiche le nombre d'appels du callback (environ 12), puis se termine.

Matériel : la LED verte de la carte (broche `LED_GREEN`), aucun montage. Même programme sur toutes
les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep

from machine import Pin, Timer

led = Pin('LED_GREEN', Pin.OUT)
appels = 0


def clignoter(timer):
    global appels
    appels += 1
    led.value(not led.value())


timer = Timer(period=250, callback=clignoter)
try:
    sleep(3)  # le programme principal attend, le timer fait clignoter la LED
finally:
    timer.deinit()
    led.off()
print('Appels du callback :', appels)
