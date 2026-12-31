"""Communication : plug and play Jacdac.

L'écran liste les six modules du kit A, en vert ceux qui sont branchés, en gris les autres, et
se met à jour dès qu'on branche ou débranche un module, sans relancer le programme. Avec deux
modules du même type, il écrit « x2 » : un seul des deux sert, et l'autre prend sa place quand on
le débranche. Chaque module branché ajoute son effet à l'anneau de LED :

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

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint l'anneau ; Ctrl-] quitte mpremote.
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
    get_bus,
)

N = 8  # LED de l'anneau du kit A

anneau = RgbRing()
curseur = Slider()
molette = RotaryButton()
capteur = LightSensor()
aimant = MagnetSensor()
bouton = KeycapButton()

# Chaque module annonce sur le bus les services qu'il rend, par leur numéro Jacdac.
TOURNER = 0x10FA29C9
MODULES = (
    ('Anneau', 0x1609D4F0),
    ('Curseur', 0x1F274746),
    ('Bouton rotatif', TOURNER),
    ('Lumière', 0x17DC9A1C),
    ('Aimant', 0x12FE180F),
    ('Bouton carré', 0x1473A263),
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


def compter():
    """Le nombre de modules branchés de chaque type, dans l'ordre de MODULES."""
    nombres = [0] * len(MODULES)
    for appareil in get_bus().devices():
        for i, (_, service) in enumerate(MODULES):
            # Le bouton rotatif a aussi le service du bouton : ne le compter qu'une fois.
            if service in appareil.services and (
                service == TOURNER or TOURNER not in appareil.services
            ):
                nombres[i] += 1
    return nombres


def afficher(nombres):
    ecran.clear()
    ecran.title('MODULES')
    hauteur = ecran.text_height() + 4
    y = (ecran.height - len(MODULES) * hauteur) // 2
    for (nom, _), nombre in zip(MODULES, nombres):
        if nombre > 1:
            nom += ' x' + str(nombre)
        x = (ecran.width - ecran.text_width(nom)) // 2
        ecran.text(nom, (x, y), GREEN if nombre else DARK)
        y += hauteur
    ecran.show()


affiches = None  # les nombres que montre l'écran
luminosite = None
flash = 0
try:
    while True:
        branches = compter()
        if branches != affiches:  # un module vient d'être branché ou débranché
            affiches = branches
            afficher(branches)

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
