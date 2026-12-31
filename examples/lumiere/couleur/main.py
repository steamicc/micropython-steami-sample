"""Lumière : lumière et couleur.

Affiche toutes les 500 ms la lumière et les trois composantes rouge, vert et bleu, en nombres bruts
du capteur, sans unité, qui augmentent avec la lumière. Boucle sans fin : Ctrl-C pour arrêter.

Matériel : le capteur APDS-9960 (I2C, `0x39`), présent sur V1a et V1b seulement, aucun montage.
Sur une V1c, qui n'a pas de capteur de lumière ni de couleur, le programme affiche le message
`E20`, puis « Pas de capteur de lumière : » suivi de la cause, et se termine.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Color, Light

lumiere = Light()
couleur = Color()

if lumiere.begin():
    couleur.begin()
    while True:
        rouge, vert, bleu = couleur.read()
        print('lumière', lumiere.read(), ' rouge', rouge, ' vert', vert, ' bleu', bleu)
        sleep_ms(500)
else:
    print('Pas de capteur de lumière :', lumiere.error())
