"""Communication : antivol Jacdac.

Une alarme pour un objet précieux : l'accéléromètre, fixé dessus, sent qu'on le déplace. Un aimant
sert de clé. L'approcher du capteur d'aimant met l'alarme en marche : reposer alors l'objet et ne
plus y toucher pendant 3 secondes. Ensuite, si l'objet bouge ou si on débranche l'accéléromètre,
la sirène sonne, l'anneau clignote en rouge et le module Haptic vibre. Approcher de nouveau
l'aimant arrête tout.

Matériel : les modules Magnet Sensor et RGB Ring du kit Jacdac A de KittenBot, les modules
Accelerometer et Haptic Output du kit B, et un aimant.

Pas encore essayé avec les vrais modules.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, l'anneau et la vibration ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Screen, no_tone, tone
from steami_screen import GREEN, LIGHT, RED, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import Accelerometer, Haptic, MagnetSensor, RgbRing  # noqa: E402

SEUIL = 0.3  # en g : plus petit, l'alarme est plus sensible
POSE_S = 3  # secondes pour reposer l'objet

objet = Accelerometer()
serrure = MagnetSensor()
vibreur = Haptic()
anneau = RgbRing()


def afficher(message, couleur, conseil):
    ecran.clear()
    ecran.title('ANTIVOL')
    ecran.text(message, color=couleur)
    ecran.subtitle(conseil, color=LIGHT)
    ecran.show()


def attendre_cle():
    while not serrure.was_detected():
        sleep_ms(50)


def a_bouge(repos):
    """Vrai si l'objet n'est plus dans sa position de repos, ou si son module est débranché."""
    x, y, z = objet.read()
    ecart = abs(x - repos[0]) + abs(y - repos[1]) + abs(z - repos[2])
    return not ecart < SEUIL  # vrai aussi pour nan


def surveiller():
    """Attend la clé ou un vol ; vrai pour un vol."""
    repos = objet.read()
    while not serrure.was_detected():
        if a_bouge(repos):
            return True
        sleep_ms(50)
    return False


def sonner():
    """La sirène, jusqu'à la clé."""
    afficher('AU VOLEUR !', RED, 'Aimant : arrêter')
    allume = False
    while not serrure.was_detected():
        allume = not allume
        if allume:
            anneau.fill((255, 0, 0))
            vibreur.vibrate(200)
            tone(1200, 200)
        else:
            anneau.clear()
            tone(800, 200)
        sleep_ms(200)
    no_tone()
    vibreur.vibrate(0)


try:
    while True:
        anneau.fill((0, 255, 0))
        afficher('Arrêté', GREEN, 'Aimant : marche')
        attendre_cle()
        tone(880, 100)
        anneau.fill((255, 120, 0))
        for reste in range(POSE_S, 0, -1):
            afficher('Poser : %d' % reste, YELLOW, 'Ne plus bouger')
            sleep_ms(1000)
        if not objet.is_connected():
            afficher('Pas de module', RED, 'Accelerometer')
            sleep_ms(2000)
            continue
        serrure.was_detected()  # oublier la clé pendant l'attente
        anneau.fill((0, 0, 255))
        afficher('En garde', LIGHT, 'Aimant : arrêter')
        if surveiller():
            sonner()
        tone(440, 100)
finally:
    no_tone()
    vibreur.vibrate(0)
    anneau.clear()
