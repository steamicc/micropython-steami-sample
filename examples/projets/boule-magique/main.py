"""Petit projet : une boule magique.

Penser à une question dont la réponse est oui ou non, poser la carte écran vers le bas, puis la
retourner : une réponse apparaît peu à peu, comme si elle remontait à la surface.

L'accéléromètre dit quelle face regarde le bas. Le programme attend d'abord `SCREEN_DOWN`, puis
`SCREEN_UP` : c'est le passage de l'un à l'autre qui compte, pas la position seule.

Pour aller plus loin : écrire ses propres réponses, ou faire en sorte que la même réponse ne sorte
pas deux fois de suite.

Matériel : l'accéléromètre et l'écran de la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import choice
from time import sleep_ms

from steami import Accelerometer, Screen
from steami_screen import BLUE, DARK, GRAY, LIGHT, WHITE

# Une ou deux lignes de dix lettres au plus : c'est la largeur du triangle
# (sur un écran de 128 pixels, les plus longues dépassent un peu)
REPONSES = [
    ['Oui'],
    ['Non'],
    ['Bien sûr'],
    ['Peut-être'],
    ['Jamais', 'de la vie'],
    ['Les astres', 'disent oui'],
    ['Demande', 'plus tard'],
    ['Ne compte', 'pas dessus'],
]

ecran = Screen()
ecran.begin()
accelerometre = Accelerometer()
accelerometre.begin()
cx, cy = ecran.center
r = ecran.radius


def dessiner(lignes, couleur):
    ecran.clear()
    ecran.triangle(
        cx,
        cy + 3 * r // 4,
        cx - 3 * r // 4,
        cy - r // 2,
        cx + 3 * r // 4,
        cy - r // 2,
        BLUE,
        fill=True,
    )
    hauteur = ecran.text_height() * 5 // 4
    y = cy - r // 5 - len(lignes) * hauteur // 2
    for ligne in lignes:
        ecran.text(ligne, at=(cx - ecran.text_width(ligne) // 2, y), color=couleur)
        y += hauteur
    ecran.show()


ecran.clear()
ecran.title('Une question ?')
ecran.text('Retourne-moi')
ecran.show()
print('Poser la carte écran vers le bas, puis la retourner')

retournee = False
while True:
    position = accelerometre.orientation()
    if position == 'SCREEN_DOWN':
        retournee = True
    elif position == 'SCREEN_UP' and retournee:
        retournee = False
        reponse = choice(REPONSES)
        print('Réponse :', ' '.join(reponse))
        for couleur in (BLUE, DARK, GRAY, LIGHT, WHITE):
            dessiner(reponse, couleur)
            sleep_ms(250)
    sleep_ms(50)
