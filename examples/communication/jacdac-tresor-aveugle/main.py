"""Communication : trésor les yeux fermés Jacdac.

Une chasse au trésor sans rien voir ni entendre. Un joueur cache un aimant sous l'un de plusieurs
gobelets. Le chercheur ferme les yeux, tient le module Haptic dans une main et promène le capteur
d'aimant avec l'autre. Plus l'aimant est proche, plus les vibrations sont fortes et rapprochées. À
partir de 80 %, une longue vibration annonce le trésor. L'écran montre la force aux spectateurs.
Éloigner alors le capteur de l'aimant, puis appuyer sur le bouton carré pour relancer une chasse.

Matériel : les modules Magnet Sensor et Keycap Button du kit Jacdac A de KittenBot, le module
Haptic Output du kit B, un aimant et quelques gobelets opaques. Le capteur ignore les champs
faibles : sa force vaut 0 en dessous d'environ 12 %.

Pas encore essayé avec les vrais modules.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et la vibration ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Screen
from steami_screen import LIGHT, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import Haptic, KeycapButton, MagnetSensor  # noqa: E402

TROUVE = 80  # force, en %, à partir de laquelle le trésor est trouvé

sonde = MagnetSensor()
vibreur = Haptic()
bouton = KeycapButton()


def afficher(force, message):
    ecran.clear()
    ecran.title('TRÉSOR')
    ecran.gauge(force, 0, 100, color=YELLOW)
    ecran.subtitle(message, color=LIGHT)
    ecran.show()


def chercher():
    """Suit la sonde jusqu'à ce qu'elle soit au-dessus du trésor."""
    affichee = -1  # la jauge à l'écran, par pas de 5 %
    derniere = ticks_ms()  # la dernière vibration
    attente = 0  # ms jusqu'à la suivante
    while True:
        force = sonde.strength()
        if force != force:  # nan : la sonde est débranchée
            force = 0
        force = int(force)
        if force >= TROUVE:
            return
        if force > 0 and ticks_diff(ticks_ms(), derniere) >= attente:
            vibreur.vibrate(80, 40 + force * 60 // 100)  # plus fort tout près
            derniere = ticks_ms()
            attente = 1000 - force * 10  # et plus rapproché
        if force // 5 != affichee:
            affichee = force // 5
            afficher(force, 'Yeux fermés !')
        sleep_ms(30)


try:
    while True:
        chercher()
        vibreur.vibrate(1500)
        afficher(100, 'Trouvé ! Appuyer')
        bouton.was_pressed()  # oublier un appui fait pendant la chasse
        while not bouton.was_pressed():
            sleep_ms(50)
finally:
    vibreur.vibrate(0)
