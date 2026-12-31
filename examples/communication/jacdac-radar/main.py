"""Communication : radar de recul Jacdac.

Le buzzer fait des bips de plus en plus rapprochés quand un obstacle approche, comme dans une
voiture qui recule. Sous 10 cm, le son est continu. Au-delà de 1 m, le radar se tait. L'écran
affiche la distance, et une barre qui se remplit.

Matériel : le module Sonar Sensor du Climate Action Kit de Forward Education, branché sur le
connecteur Jacdac de la carte, l'écran et le buzzer. Viser une surface plane et dure, comme un
livre. Sans le module, le radar se tait et l'écran le dit.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.87.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et coupe le son ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Screen, no_tone, tone
from steami_screen import GREEN, LIGHT, RED, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import SonarSensor  # noqa: E402

LOIN = 100  # cm : au-delà, le radar se tait
PRES = 10  # cm : en dessous, le son est continu
PAUSE_MAX = 700  # ms entre deux bips, à la distance LOIN
NOTE = 1000  # Hz

capteur = SonarSensor()


def pause(distance):
    """La pause entre deux bips en ms, 0 pour un son continu, None pour le silence."""
    if distance != distance or distance > LOIN:  # nan : le module est débranché
        return None
    if distance <= PRES:
        return 0
    return round((distance - PRES) / (LOIN - PRES) * PAUSE_MAX)


def afficher(distance):
    ecran.clear()
    ecran.title('RADAR')
    if distance != distance:
        ecran.subtitle('Module absent', color=LIGHT)
    else:
        couleur = RED if distance <= PRES else YELLOW if distance <= LOIN / 2 else GREEN
        ecran.value(round(distance), unit='cm', color=couleur)
        ecran.bar(max(0, LOIN - distance), LOIN, color=couleur)
    ecran.show()


try:
    while True:
        distance = capteur.distance()
        afficher(distance)
        attente = pause(distance)
        if attente is None:
            no_tone()
            sleep_ms(100)
        elif attente == 0:
            tone(NOTE)
            sleep_ms(50)
        else:
            tone(NOTE)
            sleep_ms(50)
            no_tone()
            sleep_ms(attente)
finally:
    no_tone()
