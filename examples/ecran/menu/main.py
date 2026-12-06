"""Écran : le menu.

Affiche un menu de sept éléments dont la sélection descend toute seule, un élément toutes les
800 ms, puis revient au premier. Boucle sans fin (Ctrl-C pour arrêter). Aucun bouton n'est lu.

Matériel : écran de la carte, aucun montage. L'écran de 128 px montre 6 lignes, celui de 240 px
en montre 5 : la liste défile pour garder la sélection visible.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin s'adapte à l'écran de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . run main.py`.
"""

from time import sleep_ms

from steami import Screen

screen = Screen()
screen.begin()

elements = ["Accueil", "Mesures", "Graphe", "Boussole", "Montre", "Réglages", "À propos"]
choix = 0

while True:
    screen.clear()
    screen.menu(elements, selected=choix)
    screen.show()
    choix = (choix + 1) % len(elements)  # l'indice reste dans la liste
    sleep_ms(800)
