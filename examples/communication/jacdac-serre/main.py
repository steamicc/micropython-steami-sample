"""Communication : serre automatique Jacdac.

La fenêtre de la serre s'ouvre toute seule quand il fait trop chaud. Le curseur règle la
température voulue, de 15 à 35 °C. Au-dessus, le servomoteur ouvre la fenêtre peu à peu :
fermée à la température voulue, elle est grande ouverte 5 °C plus haut. Si l'air est très humide
(80 % ou plus), elle reste entrouverte. L'anneau est bleu quand la fenêtre est fermée, vert quand
elle est un peu ouverte, rouge quand elle est presque ouverte en grand.

Matériel : les modules Slider et RGB Ring du kit Jacdac A de KittenBot, les modules Env Sensor et
Servo du kit B avec un servomoteur sur la sortie 1, et une boîte transparente avec un volet en
carton. Souffler de l'air tiède sur le capteur pour essayer.

Alimentation : brancher aussi le module Power du kit B, avec son chargeur. Le connecteur de la
carte ne fournit pas assez de courant pour un servomoteur.

Pas encore essayé avec les vrais modules.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, ferme la fenêtre et éteint l'anneau ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Screen
from steami_screen import LIGHT, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import EnvSensor, RgbRing, Servo, Slider  # noqa: E402

VOULUE_MIN = 15  # °C, curseur en bas
VOULUE_MAX = 35  # °C, curseur en haut
ECART = 5  # °C au-dessus de la température voulue pour ouvrir en grand
HUMIDE = 80  # %, à partir de là la fenêtre reste entrouverte
ENTROUVERTE = 30  # %
ANGLE_OUVERT = 90  # degrés, fenêtre grande ouverte : à régler selon le montage

capteur = EnvSensor()
curseur = Slider()
fenetre = Servo(output=1)
anneau = RgbRing()

voulue = 25


def calculer_ouverture(temperature, humidite):
    """L'ouverture de la fenêtre, de 0 (fermée) à 100 (grande ouverte)."""
    if temperature != temperature:  # nan : le capteur est débranché
        return 0
    ouverture = int((temperature - voulue) * 100 / ECART)
    ouverture = min(max(ouverture, 0), 100)
    if humidite >= HUMIDE and ouverture < ENTROUVERTE:
        ouverture = ENTROUVERTE
    return ouverture


def afficher(temperature, ouverture):
    ecran.clear()
    ecran.gauge(temperature, 0, 50, color=YELLOW)
    ecran.title('SERRE')
    # Sans capteur, deux tirets à la place de la température
    ecran.value(round(temperature, 1) if temperature == temperature else '--', unit='C')
    ecran.subtitle('Voulue : %d C' % voulue, 'Fenêtre : %d %%' % ouverture, color=LIGHT)
    ecran.show()


try:
    while True:
        position = curseur.position()
        if position == position:  # faux pour nan : le curseur est débranché
            voulue = VOULUE_MIN + int(position * (VOULUE_MAX - VOULUE_MIN) / 100)
        temperature = capteur.temperature()
        ouverture = calculer_ouverture(temperature, capteur.humidity())
        fenetre.set_angle(ouverture * ANGLE_OUVERT // 100)
        if ouverture == 0:
            anneau.fill((0, 0, 255))
        elif ouverture < 70:
            anneau.fill((0, 255, 0))
        else:
            anneau.fill((255, 0, 0))
        afficher(temperature, ouverture)
        sleep_ms(300)
finally:
    fenetre.set_angle(0)
    anneau.clear()
