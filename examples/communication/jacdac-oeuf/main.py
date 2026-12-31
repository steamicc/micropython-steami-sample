"""Communication : la course à l'œuf Jacdac.

Porter le module Accelerometer comme un œuf dans une cuillère, pendant 30 secondes, sans le
secouer. L'œuf a 8 points de solidité, les 8 LED vertes de l'anneau. Un petit choc en retire un,
un gros choc trois, et le module Haptic vibre : l'œuf se fend. S'il tombe, il est cassé tout de
suite. Au bout des 30 secondes, l'œuf est sauvé. Secouer le module lance la partie suivante.

Matériel : le module RGB Ring du kit Jacdac A de KittenBot, les modules Accelerometer et Haptic
Output du kit B, branchés sur le connecteur Jacdac de la carte, et une grande cuillère. Tenir la
carte dans l'autre main. Rattraper le module s'il tombe !

Pas encore essayé avec les vrais modules.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, l'anneau et la vibration ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Screen, tone
from steami_screen import GREEN, LIGHT, RED, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import Accelerometer, Haptic, RgbRing  # noqa: E402

N = 8  # LED de l'anneau du kit A, et solidité de l'œuf
DUREE_S = 30
PETIT = 0.4  # choc, en g d'écart avec la pesanteur : plus petit, le jeu est plus dur
GROS = 1.0

oeuf = Accelerometer()
vibreur = Haptic()
anneau = RgbRing()


def montrer(solidite):
    for i in range(N):
        anneau.set_pixel(i, (0, 255, 0) if i < solidite else (0, 0, 0))
    anneau.show()


def afficher(message, couleur, conseil):
    ecran.clear()
    ecran.title("L'OEUF")
    ecran.text(message, color=couleur, scale=2)
    ecran.subtitle(conseil, color=LIGHT)
    ecran.show()


def porter():
    """Une partie : rend la solidité qui reste, 0 si l'œuf est cassé."""
    solidite = N
    montrer(solidite)
    oeuf.was_gesture('freefall')  # oublier une chute d'avant la partie
    debut = ticks_ms()
    montre = -1  # les secondes que l'écran montre
    while solidite > 0:
        reste = DUREE_S - ticks_diff(ticks_ms(), debut) // 1000
        if reste <= 0:
            break
        if reste != montre:
            montre = reste
            afficher('%d s' % reste, YELLOW, 'Doucement !')
        choc = abs(oeuf.strength() - 1)  # au repos, la force vaut 1 g
        perte = 0
        if oeuf.was_gesture('freefall'):
            perte = solidite
        elif choc > GROS:
            perte = 3
        elif choc > PETIT:  # faux pour nan : le module est débranché
            perte = 1
        if perte:
            solidite = max(solidite - perte, 0)
            montrer(solidite)
            vibreur.vibrate(100 + 100 * perte)
            tone(300, 150)
            sleep_ms(400)  # un seul choc à la fois
        sleep_ms(20)
    return solidite


try:
    while True:
        montrer(N)
        for reste in (3, 2, 1):
            afficher(str(reste), LIGHT, 'Se préparer')
            tone(660, 80)
            sleep_ms(900)
        if porter():
            afficher('SAUVÉ !', GREEN, 'Secouer : rejouer')
            for note in (784, 988, 1175, 1568):
                tone(note, 120)
                sleep_ms(130)
        else:
            afficher('CASSÉ', RED, 'Secouer : rejouer')
            anneau.fill((255, 0, 0))
            vibreur.vibrate(800)
            tone(150, 600)
            sleep_ms(1000)
        oeuf.was_gesture('shake')  # oublier une secousse de la partie
        while not oeuf.was_gesture('shake'):
            sleep_ms(50)
finally:
    vibreur.vibrate(0)
    anneau.clear()
