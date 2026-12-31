"""Bases de Python : si, sinon si, sinon.

Choisit la couleur de la LED selon la température : bleue sous 19 °C, rouge au-dessus de 25 °C,
verte entre les deux. Une seule des trois branches est exécutée à chaque tour.

Pour aller plus loin : changer les deux seuils, ou ajouter une quatrième couleur (rouge et bleu
allumés ensemble donnent du magenta).

Matériel : le capteur de température et la LED de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep

from steami import Led, Temperature

capteur = Temperature()
capteur.begin()
led = Led()

while True:
    temperature = capteur.read()
    led.off()
    if temperature < 19:
        led.on(Led.BLUE)
        print('Trop froid :', temperature)
    elif temperature > 25:
        led.on(Led.RED)
        print('Trop chaud :', temperature)
    else:
        led.on(Led.GREEN)
        print('Bien :', temperature)
    sleep(1)
