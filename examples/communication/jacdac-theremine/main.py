"""Communication : thérémine Jacdac.

Un instrument de musique sans clavier. Le curseur choisit la note, sur la gamme de do majeur et
deux octaves : le buzzer la joue en continu, l'anneau de LED prend sa couleur et l'écran
affiche son nom. Approcher la main du capteur de lumière, sans le toucher, fait trembler la note
(vibrato) : plus la main cache le capteur, plus la note tremble. Le bouton carré coupe et remet
le son.

Matériel : les modules Slider, Light Sensor, RGB Ring et Keycap Button du kit Jacdac A de
KittenBot, branchés sur le connecteur Jacdac de la carte. Le capteur de lumière mesure la
lumière de la pièce au démarrage : ne pas le cacher à ce moment-là.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, éteint l'anneau et coupe le buzzer ; Ctrl-] quitte mpremote.
"""

from math import sin
from time import sleep_ms

from steami import Screen, no_tone, tone
from steami_screen import LIGHT, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, LightSensor, RgbRing, Slider  # noqa: E402

NOMS = ('Do', 'Ré', 'Mi', 'Fa', 'Sol', 'La', 'Si')
DEMI_TONS = (0, 2, 4, 5, 7, 9, 11)  # la gamme de do majeur, en demi-tons au-dessus de do
DO = 261.63  # fréquence du do du milieu, en Hz
GRAND = 4 if ecran.width > 128 else 2  # taille du nom de la note

curseur = Slider()
capteur = LightSensor()
anneau = RgbRing()
bouton = KeycapButton()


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


def afficher(nom):
    ecran.clear()
    ecran.title('THÉRÉMINE')
    x = (ecran.width - ecran.text_width(nom, GRAND)) // 2
    y = (ecran.height - ecran.text_height(GRAND)) // 2
    ecran.text(nom, (x, y), WHITE, GRAND)
    ecran.subtitle('Curseur : note', 'Main : vibrato', color=LIGHT)
    ecran.show()


reference = float('nan')  # la lumière de la pièce, main loin du capteur
son = True
affichee = None
t = 0
try:
    while True:
        if bouton.was_pressed():
            son = not son
        position = curseur.position()
        if position != position or not son:  # pas de curseur, ou son coupé
            no_tone()
            sleep_ms(50)
            continue
        rang = min(14, int(position * 15 / 100))  # 15 notes : do à do, deux octaves
        octave, degre = divmod(rang, 7)
        frequence = DO * 2 ** ((DEMI_TONS[degre] + 12 * octave) / 12)
        lumiere = capteur.light_level()
        if not reference > 0:  # ni mesure (nan), ni lumière (0) : on reprend la référence
            reference = lumiere
        if reference > 0 and lumiere == lumiere:
            ombre = max(0, min(1, (reference - lumiere) / reference))  # 0 sans main, 1 caché
            frequence *= 1 + 0.04 * ombre * sin(t * 1.3)  # jusqu'à 4 % de tremblement
        tone(int(frequence))
        if rang != affichee:
            affichee = rang
            anneau.fill(roue(rang * 256 // 15))
            afficher(NOMS[degre])
        t += 1
        sleep_ms(30)
finally:
    no_tone()
    anneau.clear()
