"""Petit projet : le jeu de la vie.

Une grille de cellules, vivantes ou mortes, imaginée par le mathématicien John Conway. À chaque
génération :

- une cellule vivante survit si elle a deux ou trois voisines vivantes ;
- une cellule morte naît si elle en a exactement trois.

Ces deux règles suffisent pour faire apparaître des formes stables, d'autres qui clignotent, et
d'autres qui se déplacent. A sème une nouvelle grille au hasard, B met en pause.

Le programme compte à l'envers : chaque cellule vivante ajoute 1 au compte de ses huit voisines. Les
cases mortes, bien plus nombreuses, ne coûtent presque rien.

L'écran est rond et la grille carrée : les cellules des coins vivent aussi, mais hors de l'écran. Une
forme peut donc surgir du bord.

Pour aller plus loin : dessiner un planeur, avec les cases (1,0), (2,1), (0,2), (1,2) et (2,2).

Matériel : l'écran et les boutons A et B de la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import random
from time import sleep_ms

from steami import Buttons, Screen
from steami_screen import GREEN

COTE = 24  # cellules par ligne

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
taille = ecran.width // COTE
marge = (ecran.width - COTE * taille) // 2  # pour centrer la grille


def semer():
    """Une case par octet, ligne après ligne : 1 vivante, 0 morte."""
    return bytearray(random() < 0.3 for _ in range(COTE * COTE))


def generation():
    """Compter les voisines de chaque case, puis appliquer les deux règles."""
    for case in range(COTE * COTE):
        voisines[case] = 0
    for case in range(COTE * COTE):
        if vivantes[case]:
            ligne, colonne = divmod(case, COTE)
            for dl in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dl or dc:
                        # Les bords se rejoignent : la droite touche la gauche, le haut le bas
                        voisines[(ligne + dl) % COTE * COTE + (colonne + dc) % COTE] += 1
    for case in range(COTE * COTE):
        n = voisines[case]
        vivantes[case] = n == 3 or (n == 2 and vivantes[case])


def dessiner():
    ecran.clear()
    for case in range(COTE * COTE):
        if vivantes[case]:
            ligne, colonne = divmod(case, COTE)
            x, y = marge + colonne * taille, marge + ligne * taille
            ecran.rect(x, y, taille - 1, taille - 1, GREEN, fill=True)
    ecran.subtitle(str(numero))
    ecran.show()


vivantes = semer()
voisines = bytearray(COTE * COTE)
numero = 0
pause = False

while True:
    dessiner()
    if boutons.was_pressed('B'):
        pause = not pause
    if boutons.was_pressed('A'):
        # La grille semée sera dessinée telle quelle, avant la génération suivante
        print('Génération', numero, ':', sum(vivantes), 'cellules')
        vivantes = semer()
        numero = 0
    elif not pause:
        generation()
        numero += 1
    sleep_ms(50)
