"""Communication : roue de la chance Jacdac.

Une lumière blanche tourne sur l'anneau de LED, et une LED verte marque la cible. Appuyer sur le
bouton carré quand la lumière passe sur la cible : un point, une nouvelle cible, et la roue
accélère. Appuyer à côté coûte une vie, sur trois. L'écran affiche le score et les vies. À la
fin de la partie, un appui en relance une.

Matériel : les modules RGB Ring et Keycap Button du kit Jacdac A de KittenBot, branchés sur le
connecteur Jacdac de la carte.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint l'anneau ; Ctrl-] quitte mpremote.
"""

import random
from time import sleep_ms

from steami import Screen, tone
from steami_screen import LIGHT, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, RgbRing  # noqa: E402

N = 8  # LED de l'anneau du kit A

anneau = RgbRing()
bouton = KeycapButton()


def afficher(score, vies, message):
    ecran.clear()
    ecran.title('ROUE')
    ecran.value(score, label='Score', color=WHITE)
    ecran.subtitle('Vies : ' + str(vies), message, color=LIGHT)
    ecran.show()


def dessiner(point, cible):
    for i in range(N):
        if i == point:
            anneau.set_pixel(i, (255, 255, 255))
        elif i == cible:
            anneau.set_pixel(i, (0, 255, 0))
        else:
            anneau.set_pixel(i, (0, 0, 0))
    anneau.show()


try:
    while True:
        score = 0
        vies = 3
        delai = 250  # ms par LED : la roue accélère à chaque point
        cible = random.randrange(N)
        point = 0
        afficher(score, vies, 'Appuyer sur le vert')
        bouton.was_pressed()  # oublie un appui fait avant la partie
        while vies > 0:
            dessiner(point, cible)
            sleep_ms(delai)
            if bouton.was_pressed():  # un appui pendant que la lumière était là
                if point == cible:
                    score += 1
                    delai = max(50, delai * 85 // 100)
                    cible = random.randrange(N)
                    tone(1500, 80)
                else:
                    vies -= 1
                    tone(150, 300)
                    anneau.fill((255, 0, 0))
                    sleep_ms(300)
                afficher(score, vies, 'Appuyer sur le vert')
            point = (point + 1) % N
        afficher(score, 0, 'Perdu ! Appuyer')
        anneau.clear()
        bouton.was_pressed()
        while not bouton.was_pressed():
            sleep_ms(50)
finally:
    anneau.clear()
