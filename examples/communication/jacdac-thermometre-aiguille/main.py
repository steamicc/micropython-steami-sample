"""Communication : thermomètre à aiguille Jacdac.

Un servo sert d'aiguille : il tourne de 180 à 0 degrés quand la température passe de 10 à 40 °C.
Dessiner un cadran en demi-cercle sur du carton, le coller derrière le servo, et placer une
graduation tous les 5 °C, soit tous les 30 degrés. L'écran affiche la même température, pour régler
le cadran.

Si l'aiguille tourne à l'envers du cadran, échanger les valeurs de `ANGLE_FROID` et `ANGLE_CHAUD`.

Matériel : les modules Env Sensor, Servo et Power du kit Jacdac B de KittenBot, branchés sur le
connecteur Jacdac de la carte, un servo sur la sortie 1, une aiguille en carton et l'écran. Le
module demande plus de courant que le connecteur de la carte n'en donne : brancher aussi le module
Power du kit, avec son chargeur. Sans lui, le programme affiche une ligne J05.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Screen

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import EnvSensor, Servo  # noqa: E402

FROID, CHAUD = 10, 40  # les deux bouts du cadran, en °C
ANGLE_FROID, ANGLE_CHAUD = 180, 0  # la position du servo à chaque bout, en degrés

capteur = EnvSensor()
aiguille = Servo(output=1)


def angle_pour(temperature):
    """La position du servo ; l'aiguille s'arrête au bout du cadran."""
    part = (min(CHAUD, max(FROID, temperature)) - FROID) / (CHAUD - FROID)
    return ANGLE_FROID + part * (ANGLE_CHAUD - ANGLE_FROID)


while True:
    temperature = capteur.temperature()
    ecran.clear()
    ecran.gauge(temperature, FROID, CHAUD)
    ecran.title('TEMPÉRATURE')
    ecran.value(round(temperature, 1), unit='°C')
    ecran.show()
    if temperature == temperature:  # nan si le capteur est débranché : l'aiguille ne bouge pas
        aiguille.set_angle(angle_pour(temperature))
    sleep_ms(1000)
