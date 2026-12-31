"""Petit projet : un dé à secouer.

Secouer la carte lance le dé : des faces défilent, puis la dernière reste, avec ses points. A passe
d'un dé à deux dés, B montre combien de fois chaque total est sorti.

Avec un dé, les six bâtons grandissent à peu près ensemble. Avec deux dés, le 7 sort plus souvent :
six lancers sur 36 le donnent, un seul donne 2.

Pour aller plus loin : lancer 50 fois avec deux dés, et comparer les bâtons à ceux d'un camarade.

Matériel : l'accéléromètre, l'écran et les boutons A et B de la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import randint
from time import sleep_ms

from steami import Accelerometer, Buttons, Screen
from steami_screen import BLACK, RED, WHITE, YELLOW

# Les points de chaque face, en (colonne, ligne) sur une grille de 3 sur 3
POINTS = [
    [(1, 1)],
    [(0, 0), (2, 2)],
    [(0, 0), (1, 1), (2, 2)],
    [(0, 0), (2, 0), (0, 2), (2, 2)],
    [(0, 0), (2, 0), (1, 1), (0, 2), (2, 2)],
    [(0, 0), (2, 0), (0, 1), (2, 1), (0, 2), (2, 2)],
]

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
accelerometre = Accelerometer()
accelerometre.begin()
cx, cy = ecran.center


def dessiner_de(x, cote, valeur):
    haut = cy - cote // 2
    ecran.rect(x, haut, cote, cote, WHITE, fill=True)
    for colonne, ligne in POINTS[valeur - 1]:
        px = x + (2 * colonne + 1) * cote // 6
        py = haut + (2 * ligne + 1) * cote // 6
        ecran.circle(px, py, cote // 12, RED if valeur == 1 else BLACK, fill=True)


def dessiner_lancer(des):
    cote = ecran.width // 3
    ecran.clear()
    if len(des) == 1:
        dessiner_de(cx - cote // 2, cote, des[0])
    else:
        ecart = cote // 8
        dessiner_de(cx - cote - ecart // 2, cote, des[0])
        dessiner_de(cx + ecart // 2, cote, des[1])
        ecran.subtitle('Total ' + str(sum(des)))
    ecran.show()


def dessiner_batons(sorties, nombre):
    premier, dernier = nombre, 6 * nombre
    colonnes = dernier - premier + 1
    largeur = ecran.width * 6 // 10 // colonnes
    gauche = cx - colonnes * largeur // 2
    bas = cy + ecran.height // 5
    plus_grand = max(max(sorties), 1)
    ecran.clear()
    ecran.title('Sorties')
    for i in range(colonnes):
        hauteur = sorties[premier + i] * ecran.height * 4 // 10 // plus_grand
        ecran.rect(
            gauche + i * largeur, bas - hauteur, largeur - 2, hauteur + 1, YELLOW, fill=True
        )
    ecran.subtitle(str(premier) + ' à ' + str(dernier), str(sum(sorties)) + ' lancers')
    ecran.show()


nombre_de_des = 1
sorties = [0] * 13
des = [1]
dessiner_lancer(des)
print('Secouer la carte')

while True:
    if accelerometre.is_shaken():
        for i in range(8):
            des = [randint(1, 6) for _ in range(nombre_de_des)]
            dessiner_lancer(des)
            sleep_ms(30 * i)
        sorties[sum(des)] += 1
        print('Lancer :', des)
    if boutons.was_pressed('A'):
        nombre_de_des = 3 - nombre_de_des
        sorties = [0] * 13
        des = [1] * nombre_de_des
        dessiner_lancer(des)
    if boutons.was_pressed('B'):
        dessiner_batons(sorties, nombre_de_des)
    sleep_ms(20)
