"""Avancé : interruption sur une broche.

Compte les fronts descendants du bouton A avec `Pin.irq` pendant 10 secondes, puis retire
l'interruption, affiche le nombre de fronts et se termine. Un appui peut compter plusieurs fois :
le contact rebondit pendant quelques millisecondes et chaque rebond est un front.

Matériel : le bouton A de la carte (broche `A_BUTTON`, actif à l'état bas), aucun montage. Mêmes
broches sur toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep

from machine import Pin

bouton_a = Pin('A_BUTTON', Pin.IN, Pin.PULL_UP)
fronts = 0


def appui(pin):
    global fronts
    fronts += 1


bouton_a.irq(appui, Pin.IRQ_FALLING)
print('Appuyer sur A pendant 10 secondes')
try:
    sleep(10)
finally:
    bouton_a.irq(None)  # retire l'interruption
print('Fronts descendants :', fronts)
