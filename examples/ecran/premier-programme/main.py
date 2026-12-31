"""Écran : premier programme.

Affiche une fois un titre, une température fixe (21,5 °C) et un sous-titre, puis s'arrête :
l'image reste à l'écran. Si l'écran ne démarre pas, la console série (`mpremote`) écrit « Pas
d'écran : » suivi de la cause, et rien n'est dessiné.

Matériel : écran de la carte, aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.
`begin()` réserve en mémoire l'image dans laquelle le programme dessine : il se place au
début. Rien n'apparaît avant `show()`.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Screen

screen = Screen()
if screen.begin():  # réserve l'image en mémoire, au début du programme
    screen.clear()
    screen.title('STeaMi')
    screen.value(21.5, unit='°C', label='TEMP')
    screen.subtitle('Bonjour !')
    screen.show()
else:
    print("Pas d'écran :", screen.error())
