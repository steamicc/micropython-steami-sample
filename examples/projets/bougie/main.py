"""Petit projet : une bougie à souffler.

Une flamme danse sur l'écran. Souffler sur la carte l'éteint : un filet de fumée monte. A la
rallume.

Le microphone entend le souffle comme un bruit fort qui dure. Un claquement est fort aussi, mais
bref : la flamme ne s'éteint que si le bruit dépasse `SEUIL_DB` pendant `DUREE` images de suite.

Pour aller plus loin : dessiner trois bougies, à éteindre d'un seul souffle, ou régler le seuil sur
le bruit de la pièce.

Matériel : le microphone, l'écran et le bouton A de la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import randint
from time import sleep_ms

from steami import Buttons, Microphone, Screen
from steami_screen import GRAY, LIGHT, RED, WHITE, YELLOW

SEUIL_DB = 75
DUREE = 4  # images de suite au-dessus du seuil

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
micro = Microphone()
micro.begin()

cx, cy = ecran.center
u = ecran.width // 24  # unité du dessin : 10 pixels sur l'écran de 240
haut_cire = cy + 2 * u


def dessiner_cire():
    ecran.clear()
    ecran.rect(cx - 2 * u, haut_cire, 4 * u, 8 * u, LIGHT, fill=True)
    ecran.line(cx, haut_cire - u, cx, haut_cire, GRAY)


def dessiner_flamme(couchee):
    # La pointe bouge un peu à chaque image, beaucoup quand on souffle
    pointe = randint(-u // 2, u // 2) + (3 * u if couchee else 0)
    base = haut_cire - u
    ecran.circle(cx, base - u, 3 * u // 2, RED, fill=True)
    ecran.triangle(
        cx - 3 * u // 2,
        base - u,
        cx + 3 * u // 2,
        base - u,
        cx + pointe,
        base - 6 * u,
        RED,
        fill=True,
    )
    ecran.circle(cx, base - u // 2, u, YELLOW, fill=True)
    ecran.triangle(
        cx - u,
        base - u // 2,
        cx + u,
        base - u // 2,
        cx + pointe // 2,
        base - 4 * u,
        YELLOW,
        fill=True,
    )
    ecran.circle(cx, base - u // 4, u // 2, WHITE, fill=True)


def dessiner_fumee(etape):
    for i in range(4):
        y = haut_cire - (2 + 2 * i + etape % 2) * u
        x = cx + (u if (i + etape) % 2 else -u) // 2
        ecran.circle(x, y, (i + 2) * u // 4, GRAY)


allumee = True
images_fortes = 0
etape = 0
print('Souffler pour éteindre')

while True:
    souffle = micro.is_loud(SEUIL_DB)
    appui = boutons.was_pressed('A')  # lu à chaque image : un appui flamme allumée est oublié
    dessiner_cire()
    if allumee:
        images_fortes = images_fortes + 1 if souffle else 0
        dessiner_flamme(souffle)
        if images_fortes >= DUREE:
            allumee = False
            etape = 0
            print('Éteinte')
    else:
        if etape < 12:
            dessiner_fumee(etape)
        else:
            ecran.title('A : rallumer')
        etape += 1
        if appui:
            allumee = True
            images_fortes = 0
            print('Allumée')
    ecran.show()
    sleep_ms(60)
