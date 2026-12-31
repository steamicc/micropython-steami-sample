"""IO : entrée numérique.

Pendant 15 secondes, surveille la broche P1 et écrit sur la console série (`mpremote`) chaque
changement : `P1 relié à GND` quand un fil la relie à la masse, `P1 en l'air` quand il est
retiré. Puis le programme se termine.

Matériel : un fil (ou un contact) entre la broche P1 et GND. Même montage sur toutes les
révisions. Aucune résistance : la broche utilise sa résistance de rappel interne (`PULL_UP`).

Au repos, la résistance de rappel tire P1 à 1 ; le contact la ramène à 0.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from machine import Pin

contact = Pin('P1', Pin.IN, Pin.PULL_UP)

print('Relier P1 à GND, pendant 15 secondes')
dernier = None
debut = ticks_ms()
while ticks_diff(ticks_ms(), debut) < 15000:
    niveau = contact.value()
    if niveau != dernier:
        if niveau == 0:
            print('P1 relié à GND')
        else:
            print("P1 en l'air")
        dernier = niveau
    sleep_ms(20)
