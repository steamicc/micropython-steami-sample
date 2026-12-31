"""Microphone : le driver partagé.

Lit les échantillons du microphone à la place de la classe `Microphone`, avec le driver que la
bibliothèque a déjà démarré et calibré. Chaque seconde, la console donne le nombre d'échantillons
lus (environ 16 000), ceux qui attendent encore dans la mémoire du driver, et ceux qui se sont
perdus depuis le démarrage parce que le programme lisait trop lentement.

Matériel : le microphone de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from array import array
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Steami

pilote = Steami.imp34dt05()  # démarré, calibration appliquée, ou None

if pilote is None:
    print("Aucun son : le microphone n'envoie rien")
else:
    tampon = array('h', bytes(2 * 256))
    lus = 0
    derniere_ligne = ticks_ms()
    while True:
        # Vider la mémoire du driver : une fois pleine, les nouveaux échantillons se perdent
        while True:
            nombre = pilote.readinto(tampon)
            lus += nombre
            if nombre < len(tampon):
                break
        if ticks_diff(ticks_ms(), derniere_ligne) >= 1000:
            derniere_ligne = ticks_ms()
            print(
                'Lus :', lus, ' en attente :', pilote.available(), ' perdus :', pilote.overruns()
            )
            lus = 0
        sleep_ms(10)
