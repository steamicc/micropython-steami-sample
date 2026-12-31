"""Communication : connecteur Jacdac.

Envoie le texte `STeaMi` sur la ligne du connecteur Jacdac (USART1, 9600 bauds), le relit et
l'affiche, puis se termine.

Matériel : aucun montage. Débrancher les modules Jacdac : ils parlent sur la même ligne. D'après
le schéma, TX (PB6) et RX (PB7) sont reliés tous les deux à l'unique ligne de données, par des
résistances de faible valeur : la carte reçoit donc tout ce qu'elle envoie (liaison à
l'alternat). Même programme sur toutes les révisions.

Ce programme teste la ligne, sans le protocole Jacdac. Pour les modules Jacdac de KittenBot, voir
les programmes `jacdac-*` de la même page, qui utilisent la bibliothèque `jacdac`.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from machine import UART

uart = UART(1, 9600, timeout=100)  # USART1, connecteur Jacdac
uart.read()  # vide ce qui a été reçu avant
uart.write(b'STeaMi')
sleep_ms(20)
print('Relu :', uart.read())  # b'STeaMi' : TX et RX partagent la ligne
