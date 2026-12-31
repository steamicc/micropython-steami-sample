"""Communication : vote de la classe Jacdac.

Un vote à main levée, avec des boutons. Chaque personne vote une fois : bouton carré pour OUI,
appui sur le bouton rotatif pour NON. L'écran trace les deux colonnes et les nombres de voix ;
l'anneau de LED se partage en vert (oui) et en rouge (non), selon les proportions. Approcher
l'aimant du capteur d'aimant remet le vote à zéro.

Matériel : les modules Keycap Button, Rotary Button, Magnet Sensor et RGB Ring du kit Jacdac A
de KittenBot, branchés sur le connecteur Jacdac de la carte, et un aimant. Les câbles
permettent de poser les deux boutons loin de la carte.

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
from steami_screen import GREEN, LIGHT, RED, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, MagnetSensor, RgbRing, RotaryButton  # noqa: E402

N = 8  # LED de l'anneau du kit A
BAS = ecran.height * 2 // 3  # le pied des colonnes, les voix s'écrivent dessous
HAUT_MAX = ecran.height * 2 // 5  # la plus haute colonne
LARGEUR = ecran.width // 6

oui = KeycapButton()
non = RotaryButton()
aimant = MagnetSensor()
anneau = RgbRing()


def afficher(voix_oui, voix_non):
    ecran.clear()
    ecran.title('VOTE')
    plus = max(voix_oui, voix_non, 1)
    for numero, (voix, couleur, nom) in enumerate(
        ((voix_oui, GREEN, 'OUI'), (voix_non, RED, 'NON'))
    ):
        x = ecran.width // 2 + (numero * 2 - 1) * LARGEUR - LARGEUR // 2
        hauteur = HAUT_MAX * voix // plus
        ecran.rect(x, BAS - hauteur, LARGEUR, hauteur, couleur, fill=True)
        texte = nom + ' ' + str(voix)
        ecran.text(texte, (x + (LARGEUR - ecran.text_width(texte)) // 2, BAS + 4), WHITE)
    ecran.subtitle('Aimant : remise à zéro', color=LIGHT)
    ecran.show()


def partager(voix_oui, voix_non):
    total = voix_oui + voix_non
    verts = round(voix_oui * N / total) if total else 0
    for i in range(N):
        if not total:
            couleur = (20, 20, 20)  # pas encore de vote
        elif i < verts:
            couleur = (0, 255, 0)
        else:
            couleur = (255, 0, 0)
        anneau.set_pixel(i, couleur)
    anneau.show()


voix_oui = voix_non = 0
affiche = None
oui.get_presses()  # un appui avant le début ne compte pas
non.get_presses()
try:
    while True:
        appuis = oui.get_presses()  # les appuis depuis la dernière lecture
        if appuis:
            voix_oui += appuis
            tone(1200, 60)
        appuis = non.get_presses()
        if appuis:
            voix_non += appuis
            tone(400, 60)
        if aimant.was_detected():
            voix_oui = voix_non = 0
            tone(2000, 150)
        if (voix_oui, voix_non) != affiche:
            affiche = (voix_oui, voix_non)
            afficher(voix_oui, voix_non)
            partager(voix_oui, voix_non)
        sleep_ms(50)
finally:
    anneau.clear()
