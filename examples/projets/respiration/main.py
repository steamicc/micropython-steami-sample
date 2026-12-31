"""Petit projet : une respiration guidée.

Un cercle grandit pendant qu'on inspire, s'arrête, puis rétrécit pendant qu'on souffle. Suivre son
rythme quelques minutes aide à se calmer. A met en pause.

La taille du cercle suit la part du temps écoulé dans l'étape, entre 0 et 1 : elle ne dépend pas de
la vitesse du dessin.

Pour aller plus loin : changer les durées (le souffle est plus long que l'inspiration), ou compter
les respirations d'une minute.

Matériel : l'écran et le bouton A de la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen
from steami_screen import BLUE, WHITE

# Chaque étape : son nom, sa durée en ms, la taille au début et à la fin (de 0 à 1)
ETAPES = [
    ('Inspire', 4000, 0, 1),
    ('Bloque', 2000, 1, 1),
    ('Souffle', 6000, 1, 0),
]

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
cx, cy = ecran.center
petit = ecran.radius // 3
grand = ecran.radius * 9 // 10


def dessiner(texte, taille, bas=''):
    ecran.clear()
    ecran.circle(cx, cy, int(petit + (grand - petit) * taille), BLUE, fill=True)
    ecran.text(texte, color=WHITE)
    if bas:
        ecran.subtitle(bas)
    ecran.show()


def attendre_reprise():
    dessiner('Pause', 0, 'A : reprendre')
    while not boutons.was_pressed('A'):
        sleep_ms(50)


compte = 0
while True:
    for texte, duree, depart, arrivee in ETAPES:
        debut = ticks_ms()
        passe = 0
        while passe < duree:
            dessiner(texte, depart + (arrivee - depart) * passe / duree)
            if boutons.was_pressed('A'):
                attendre_reprise()
                debut = ticks_ms()  # reprendre l'étape au début
            passe = ticks_diff(ticks_ms(), debut)
    compte += 1
    print('Respirations :', compte)
