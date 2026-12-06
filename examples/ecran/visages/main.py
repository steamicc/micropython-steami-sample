"""Écran : un visage personnel.

Dessine une fois, puis s'arrête, un visage en pixel art qui fait un clin d'œil (8 octets, un par
ligne de haut en bas, le bit 0x80 à gauche), avec le titre « Salut » en rouge au-dessus.

Matériel : écran de la carte, aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . run main.py`.
"""

from steami import Screen
from steami_screen import RED

CLIN_D_OEIL = (0x00, 0x04, 0x64, 0x00, 0x00, 0x42, 0x3C, 0x00)

screen = Screen()
screen.begin()
screen.clear()
screen.face(CLIN_D_OEIL, compact=True)
screen.title("Salut", color=RED)
screen.show()
