"""Écran : le visage, version en blocs.

Efface l'écran, puis dessine un visage heureux en taille normale. Le programme s'arrête après le
dessin : aucun bouton n'intervient.

Matériel : écran de la carte, aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin garde la même place sur les deux écrans.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . run main-vittascience.py`.
"""

from steami import Screen

ecran = Screen()
ecran.begin()

ecran.clear()
ecran.face('happy', compact=False)
ecran.show()
