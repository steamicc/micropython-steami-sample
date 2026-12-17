"""Communication : plug and play Jacdac.

L'écran liste les six modules du kit A, en vert ceux qui sont branchés, en gris les autres, et
se met à jour dès qu'on branche ou débranche un module, sans relancer le programme. Chaque
module branché ajoute son effet à l'anneau de LED :

- le curseur choisit le nombre de LED allumées ;
- le bouton rotatif change la couleur ;
- le capteur de lumière règle la luminosité (la main au-dessus baisse l'anneau) ;
- l'aimant approché du capteur d'aimant rend l'anneau rouge ;
- un appui sur le bouton carré fait un flash blanc.

Commencer avec l'anneau seul, puis brancher les modules un par un pendant que le programme
tourne. Au démarrage, chaque module absent écrit une ligne J01 dans la console : c'est normal.

Matériel : les modules du kit Jacdac A de KittenBot (RGB Ring, Slider, Rotary Button, Light
Sensor, Magnet Sensor, Keycap Button), branchés sur le connecteur Jacdac de la carte, dans
n'importe quel ordre et à n'importe quel moment.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote mount . run main.py`. Ctrl-C arrête le
programme et éteint l'anneau.
"""

from time import sleep_ms

from steami import Screen
from steami_screen import DARK, GREEN

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import (  # noqa: E402
    KeycapButton,
    LightSensor,
    MagnetSensor,
    RgbRing,
    RotaryButton,
    Slider,
)

N = 8  # LED de l'anneau du kit A

anneau = RgbRing()
curseur = Slider()
molette = RotaryButton()
capteur = LightSensor()
aimant = MagnetSensor()
bouton = KeycapButton()
MODULES = (
    ('Anneau', anneau),
    ('Curseur', curseur),
    ('Bouton rotatif', molette),
    ('Lumière', capteur),
    ('Aimant', aimant),
    ('Bouton carré', bouton),
)


def roue(t):
    """Couleur de l'arc-en-ciel pour t de 0 à 255."""
    t = int(t) % 256
    if t < 85:
        return (255 - 3 * t, 3 * t, 0)
    if t < 170:
        t -= 85
        return (0, 255 - 3 * t, 3 * t)
    t -= 170
    return (3 * t, 0, 255 - 3 * t)


def afficher(presents):
    ecran.clear()
    ecran.title('MODULES')
    hauteur = ecran.text_height() + 4
    y = (ecran.height - len(MODULES) * hauteur) // 2
    for (nom, _), present in zip(MODULES, presents):
        x = (ecran.width - ecran.text_width(nom)) // 2
        ecran.text(nom, (x, y), GREEN if present else DARK)
        y += hauteur
    ecran.show()


affiches = None
luminosite = None
flash = 0
try:
    while True:
        presents = tuple(module.is_connected() for _, module in MODULES)
        if presents != affiches:  # un module vient d'être branché ou débranché
            affiches = presents
            afficher(presents)

        # Un module absent donne nan (nan != nan) : son effet ne s'applique pas.
        nombre = N
        position = curseur.position()
        if position == position:
            nombre = round(position * N / 100)
        couleur = (0, 0, 255)
        crans = molette.position()
        if crans == crans:
            couleur = roue(crans * 256 / 20)  # un tour : tout l'arc-en-ciel
        lumiere = capteur.light_level()
        if lumiere == lumiere and int(lumiere) // 5 != luminosite:
            luminosite = int(lumiere) // 5
            anneau.set_brightness(3 + lumiere * 30 / 100)  # 3 à 33 %
        if aimant.is_detected():
            couleur = (255, 0, 0)
        if bouton.was_pressed():
            flash = 4  # le flash dure 4 tours de boucle, 200 ms
        if flash:
            flash -= 1
            couleur = (255, 255, 255)
            nombre = N

        for i in range(N):
            anneau.set_pixel(i, couleur if i < nombre else (0, 0, 0))
        anneau.show()
        sleep_ms(50)
finally:
    anneau.clear()
