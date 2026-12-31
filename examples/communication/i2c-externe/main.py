"""Communication : bus I2C externe.

Cherche les modules branchés sur le bus externe (I2C3) et affiche la liste de leurs adresses, puis
se termine.

Matériel : un module STEMMA QT ou Qwiic sur l'un des connecteurs J3 ou J4 (câblés en parallèle), ou
un composant sur les broches P19 (SCL) et P20 (SDA) du connecteur edge. Brancher le module avant de
lancer le programme : la carte n'a pas de résistance de tirage sur l'I2C3, ce sont les modules
STEMMA QT et Qwiic qui tirent SDA et SCL au 3V3. Sans module, le résultat n'a pas de sens (liste
vide ou adresses qui n'existent pas). Un composant nu demande deux résistances de 4,7 kohms vers le
3V3.

Selon la révision : connecteurs JST PH 4 broches (pas de 2 mm) sur une V1a ou une V1b, qui
demandent un câble adaptateur JST PH vers JST SH ; connecteurs JST SH 4 broches (pas de 1 mm) sur
une V1c, où un câble STEMMA QT ou Qwiic se branche directement.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from machine import I2C

i2c = I2C('I2CEXT')  # ou I2C(3)
addresses = i2c.scan()
print('Modules :', [hex(address) for address in addresses])
