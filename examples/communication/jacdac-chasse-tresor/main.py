"""Communication : chasse au trésor Jacdac.

Un joueur cache un aimant sous l'un de plusieurs gobelets retournés, pendant que l'autre ne
regarde pas. Le chercheur promène le capteur d'aimant au-dessus des gobelets, au bout de son
câble, comme une sonde : plus l'aimant est proche, plus l'anneau de LED se remplit (du vert au
rouge), plus la jauge de l'écran monte et plus les bips du buzzer se rapprochent. Au-dessus de
80 %, le trésor est trouvé. Un appui sur le bouton carré relance une chasse.

Matériel : les modules Magnet Sensor, RGB Ring et Keycap Button du kit Jacdac A de KittenBot,
branchés sur le connecteur Jacdac de la carte, un aimant et quelques gobelets opaques. Le
capteur ignore les champs faibles : sa force vaut 0 en dessous d'environ 12 %.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint l'anneau ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

from steami import Screen, tone
from steami_screen import LIGHT, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, MagnetSensor, RgbRing  # noqa: E402

N = 8  # LED de l'anneau du kit A
TROUVE = 80  # force, en %, à partir de laquelle le trésor est trouvé

sonde = MagnetSensor()
anneau = RgbRing()
bouton = KeycapButton()


def afficher(force, message):
    ecran.clear()
    ecran.title('TRÉSOR')
    ecran.gauge(force, 0, 100, color=YELLOW)
    ecran.subtitle(message, color=LIGHT)
    ecran.show()


def remplir(force):
    """Autant de LED que de force, du vert (loin) au rouge (tout près)."""
    allumees = round(force * N / 100)
    for i in range(N):
        couleur = (255 * i // (N - 1), 255 - 255 * i // (N - 1), 0) if i < allumees else (0, 0, 0)
        anneau.set_pixel(i, couleur)
    anneau.show()


try:
    while True:
        affichee = None
        prochain_bip = ticks_ms()
        force = 0
        while force < TROUVE:
            force = sonde.strength()
            if force != force:  # nan : la sonde est débranchée
                force = 0
            remplir(force)
            if force > 0 and ticks_diff(ticks_ms(), prochain_bip) >= 0:
                tone(800 + int(force) * 10, 30)  # plus aigu et plus rapproché tout près
                prochain_bip = ticks_add(ticks_ms(), 1000 - int(force) * 9)
            if int(force) // 5 != affichee:
                affichee = int(force) // 5
                afficher(force, "Cherche l'aimant")
            sleep_ms(30)
        afficher(100, 'Trouvé ! Appuyer')
        for note in (784, 988, 1175, 1568):
            tone(note, 120)
            sleep_ms(130)
        bouton.was_pressed()
        while not bouton.was_pressed():
            sleep_ms(50)
finally:
    anneau.clear()
