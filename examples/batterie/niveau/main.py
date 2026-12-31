"""Batterie : niveau.

Affiche toutes les 2 secondes la charge (%), la tension (V) et le courant moyen (mA) de la
batterie, avec « (en charge) » quand le courant est positif. Boucle sans fin : Ctrl-C pour arrêter.

Matériel : la jauge BQ27441 de la carte (I2C, `0x55`) et une batterie branchée. Sans batterie
(carte alimentée par l'USB seul), la jauge ne répond pas : le programme affiche « Pas de jauge : »
suivi de la cause et se termine. Même programme sur toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Battery

batterie = Battery()

if batterie.begin():
    while True:
        print(
            '{} %  {:.2f} V  {} mA{}'.format(
                batterie.percent(),
                batterie.voltage(),
                batterie.current(),
                '  (en charge)' if batterie.is_charging() else '',
            )
        )
        sleep(2)
else:
    print('Pas de jauge :', batterie.error())
