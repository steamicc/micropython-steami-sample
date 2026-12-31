"""Communication : course à deux joueurs Jacdac.

Deux joueurs, deux modules : le joueur rouge tape sur le bouton carré, le joueur bleu appuie
sur le bouton rotatif. Après le compte à rebours, chaque appui fait avancer la lumière du
joueur sur l'anneau de LED et sa barre sur l'écran. Le premier à 30 appuis gagne. Un appui de
l'un ou l'autre relance une course.

Matériel : les modules Keycap Button, Rotary Button et RGB Ring du kit Jacdac A de KittenBot,
branchés sur le connecteur Jacdac de la carte. Les câbles permettent d'écarter les joueurs.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint l'anneau ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Screen, tone
from steami_screen import BLUE, RED, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, RgbRing, RotaryButton  # noqa: E402

N = 8  # LED de l'anneau du kit A
ARRIVEE = 30  # appuis pour gagner

rouge = KeycapButton()
bleu = RotaryButton()
anneau = RgbRing()

# Chercher les modules maintenant : cela prend plus d'une demi-seconde. Au départ de la course,
# les premiers appuis seraient perdus.
for module in (rouge, bleu, anneau):
    module.is_connected()


def piste(a, b):
    """La lumière de chaque joueur sur l'anneau, violette quand ils sont côte à côte."""
    for i in range(N):
        couleur = (255 if i == a % N else 0, 0, 255 if i == b % N else 0)
        anneau.set_pixel(i, couleur)
    anneau.show()


def barres(a, b, message):
    ecran.clear()
    ecran.title('COURSE')
    largeur = ecran.width * 2 // 3
    hauteur = ecran.height // 10
    x = (ecran.width - largeur) // 2
    for numero, (appuis, couleur) in enumerate(((a, RED), (b, BLUE))):
        y = ecran.height * (2 + numero) // 5
        ecran.rect(x, y, largeur, hauteur, couleur)
        ecran.rect(x, y, largeur * min(appuis, ARRIVEE) // ARRIVEE, hauteur, couleur, fill=True)
    ecran.subtitle(message, color=WHITE)
    ecran.show()


try:
    while True:
        for nombre in (3, 2, 1):
            ecran.clear()
            ecran.value(nombre, label='Prêts ?')
            ecran.show()
            tone(440, 150)
            sleep_ms(1000)
        tone(880, 400)
        rouge.get_presses()  # un appui avant le départ ne compte pas
        bleu.get_presses()
        a = b = 0
        while a < ARRIVEE and b < ARRIVEE:
            a += rouge.get_presses()  # les appuis depuis la dernière lecture
            b += bleu.get_presses()
            piste(a, b)
            barres(a, b, 'Partez !')
        gagnant, couleur = ('ROUGE', (255, 0, 0)) if a >= b else ('BLEU', (0, 0, 255))
        anneau.fill(couleur)
        barres(a, b, gagnant + ' GAGNE')
        for note in (523, 659, 784, 1047):
            tone(note, 150)
            sleep_ms(160)
        sleep_ms(1000)
        rouge.was_pressed()
        bleu.was_pressed()
        while not (rouge.was_pressed() or bleu.was_pressed()):
            sleep_ms(50)
finally:
    anneau.clear()
