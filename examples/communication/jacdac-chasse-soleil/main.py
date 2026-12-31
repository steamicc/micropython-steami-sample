"""Communication : chasse au soleil Jacdac.

Où orienter un panneau solaire ? Tourner lentement le module dans toutes les directions : l'écran
montre la lumière reçue et garde le record. Quand on repasse par la meilleure direction, la jauge
devient verte. Le bouton A efface le record, pour recommencer à une autre heure ou dans une autre
pièce.

Matériel : le module Solar Sensor du Climate Action Kit de Forward Education, branché sur le
connecteur Jacdac de la carte, l'écran et le bouton A. Ne jamais regarder le soleil en face : c'est
l'écran qu'il faut regarder. Sans le module, l'écran affiche `--`.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.87.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Screen
from steami_screen import GREEN, LIGHT, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

from jacdac import SolarSensor  # noqa: E402

MARGE = 3  # à moins de 3 points du record, la direction est bonne

capteur = SolarSensor()


def nouveau_record(record, lumiere):
    """Le plus grand des deux ; nan, quand le module est débranché, ne change rien."""
    return lumiere if lumiere > record else record


def bonne_direction(record, lumiere):
    return record > 0 and lumiere >= record - MARGE


def afficher(lumiere, record):
    couleur = GREEN if bonne_direction(record, lumiere) else YELLOW
    ecran.clear()
    ecran.gauge(lumiere, 0, 100, color=couleur)
    ecran.title('SOLEIL')
    ecran.value(round(lumiere) if lumiere == lumiere else lumiere, unit='%', color=couleur)
    ecran.subtitle('Record {} %'.format(round(record)), color=LIGHT)
    ecran.show()


record = 0
while True:
    if boutons.was_pressed('A'):
        record = 0
    lumiere = capteur.light_level()
    record = nouveau_record(record, lumiere)
    afficher(lumiere, record)
    sleep_ms(50)
