"""Bases de Python : les listes.

Parcourt une liste de planètes avec la croix : droite pour la suivante, gauche pour la précédente.
Une liste garde plusieurs valeurs dans l'ordre ; `planetes[0]` est la première, et `len(planetes)`
donne leur nombre.

Après la dernière, `%` ramène à la première : le reste de la division reste toujours entre 0 et le
nombre d'éléments moins 1.

Pour aller plus loin : remplacer les planètes par une autre liste, ou en ajouter une au démarrage
avec `append()`.

Matériel : la croix et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Screen

planetes = ['Mercure', 'Vénus', 'Terre', 'Mars', 'Jupiter', 'Saturne', 'Uranus', 'Neptune']

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

rang = 0

while True:
    if boutons.was_pressed('RIGHT'):
        rang = (rang + 1) % len(planetes)
    if boutons.was_pressed('LEFT'):
        rang = (rang - 1) % len(planetes)

    ecran.clear()
    ecran.title('Planètes')
    ecran.text(planetes[rang])
    ecran.subtitle(str(rang + 1) + ' sur ' + str(len(planetes)))
    ecran.show()
    sleep_ms(50)
