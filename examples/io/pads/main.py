"""IO : lire le pad P24.

Règle le pad P24 en entrée avec tirage vers le haut, puis écrit chaque seconde sa valeur sur la
console série (`mpremote`) : 1 tant que le pad P24 est libre, 0 quand il est relié à la masse (GND).
Boucle sans fin (Ctrl-C pour arrêter).

Matériel : le pad P24 de l'expandeur de la carte, sur toutes les révisions. Pour voir passer la
valeur à 0, toucher P24 et GND avec un fil à pince crocodile.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import PAD_P24, Pad

pad_p24 = Pad(PAD_P24)

pad_p24.set_input(True)

while True:
    print(str(pad_p24.read()))
    sleep(1)
