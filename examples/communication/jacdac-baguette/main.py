"""Communication : baguette magique Jacdac.

Le module Accelerometer, au bout d'une baguette, commande une bande de LED. Le tenir à plat,
composants vers le haut et texte lisible, puis faire un geste :

- pencher à gauche : une comète bleue file vers le début de la bande ;
- pencher à droite : une comète verte file vers la fin ;
- baisser le bord du bas (celui du côté du corps) : un soleil se lève au milieu ;
- secouer : des étincelles ;
- baisser le bord du haut : tout s'éteint.

Matériel : les modules Accelerometer et RGB Strip du kit Jacdac B de KittenBot, une bande de LED et
une baguette. Régler LONGUEUR sur le nombre de LED de la bande.

Alimentation : brancher aussi le module Power du kit B, avec son chargeur. Le connecteur de la
carte ne fournit pas assez de courant pour une bande de LED.

Pas encore essayé avec les vrais modules.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint la bande ; Ctrl-] quitte mpremote.
"""

from random import randrange
from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

from steami import Screen, tone
from steami_screen import LIGHT

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import Accelerometer, RgbStrip  # noqa: E402

LONGUEUR = 30  # LED de la bande, 32 au plus
QUEUE = 8  # LED de la queue des comètes
PAS = 2  # LED parcourues par une comète à chaque image
PERIODE_MS = 100  # dix images par seconde

RIEN, COMETE_BLEUE, COMETE_VERTE, SOLEIL, ETINCELLES = 0, 1, 2, 3, 4
NOMS = ('Éteint', 'Comète bleue', 'Comète verte', 'Soleil', 'Étincelles')
# Secouer penche aussi le module : chercher la secousse en premier.
GESTES = (
    ('shake', ETINCELLES),
    ('tilt_left', COMETE_BLEUE),
    ('tilt_right', COMETE_VERTE),
    ('tilt_up', SOLEIL),
    ('tilt_down', RIEN),
)

baguette = Accelerometer()
bande = RgbStrip(length=LONGUEUR)
eclats = bytearray(LONGUEUR)  # la lumière de chaque étincelle


def afficher(effet):
    ecran.clear()
    ecran.title('BAGUETTE')
    ecran.text(NOMS[effet])
    ecran.subtitle('Pencher', 'ou secouer', color=LIGHT)
    ecran.show()


def lire_geste(effet):
    """L'effet du geste fait depuis la dernière lecture, sinon l'effet en cours."""
    choisi = effet
    trouve = False
    for geste, nouveau in GESTES:
        # Lire tous les gestes, pour oublier ceux qui accompagnent le premier.
        if baguette.was_gesture(geste) and not trouve:
            trouve = True
            choisi = nouveau
    return choisi


def comete(tete, sens, bleue):
    """Une tête brillante et une queue de plus en plus sombre derrière elle."""
    for i in range(LONGUEUR):
        distance = (tete - i) * sens % LONGUEUR
        lumiere = 255 * (QUEUE - distance) // QUEUE if distance < QUEUE else 0
        bande.set_pixel(i, (0, 0, lumiere) if bleue else (0, lumiere, 0))
    bande.show()


def soleil(rayon):
    """Le soleil grandit depuis le milieu de la bande."""
    for i in range(LONGUEUR):
        bande.set_pixel(i, (255, 120, 0) if abs(i - LONGUEUR // 2) <= rayon else (0, 0, 0))
    bande.show()


def etincelles():
    """Chaque étincelle s'éteint peu à peu ; une nouvelle s'allume au hasard."""
    for i in range(LONGUEUR):
        eclats[i] = eclats[i] * 4 // 5
    eclats[randrange(LONGUEUR)] = 255
    for i in range(LONGUEUR):
        bande.set_pixel(i, (eclats[i], eclats[i], eclats[i]))
    bande.show()


try:
    effet = RIEN
    etape = 0  # images depuis le début de l'effet
    bande.clear()
    afficher(effet)
    prochain = ticks_ms()
    while True:
        nouveau = lire_geste(effet)
        if nouveau != effet:
            effet = nouveau
            etape = 0
            tone(440 + 110 * effet, 80)
            if effet == RIEN:
                bande.clear()
            afficher(effet)
        if effet == COMETE_BLEUE:
            comete(LONGUEUR - 1 - etape * PAS % LONGUEUR, -1, True)
        elif effet == COMETE_VERTE:
            comete(etape * PAS % LONGUEUR, 1, False)
        elif effet == SOLEIL:
            soleil(min(etape, LONGUEUR))
        elif effet == ETINCELLES:
            etincelles()
        etape += 1
        # Un horaire fixe : un tour trop long est rattrapé par les suivants.
        prochain = ticks_add(prochain, PERIODE_MS)
        attente = ticks_diff(prochain, ticks_ms())
        if attente > 0:
            sleep_ms(attente)
        elif attente < -PERIODE_MS:  # trop de retard : repartir de maintenant
            prochain = ticks_ms()
finally:
    bande.clear()
