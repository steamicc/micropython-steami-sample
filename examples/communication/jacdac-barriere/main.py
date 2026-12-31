"""Communication : barrière de parking Jacdac.

Un appui sur le bouton carré lève la barrière et l'anneau passe du rouge au vert. Le capteur de
lumière, posé au sol sous la barrière, voit passer la voiture : elle lui cache la lumière. Une
fois la voiture passée, la barrière redescend, et l'écran compte une voiture de plus. Si une
voiture s'arrête dessous, la barrière attend ; si elle arrive pendant la descente, la barrière
remonte. Sans voiture, la barrière se referme au bout de 8 secondes.

Matériel : les modules Keycap Button, Light Sensor et RGB Ring du kit Jacdac A de KittenBot, le
module Servo du kit B avec un servomoteur sur la sortie 1, un bras en carton et une petite
voiture. Garder le capteur bien éclairé.

Alimentation : brancher aussi le module Power du kit B, avec son chargeur. Le connecteur de la
carte ne fournit pas assez de courant pour un servomoteur.

Pas encore essayé avec les vrais modules.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, éteint l'anneau et laisse la barrière où elle est ; Ctrl-]
quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Screen, tone
from steami_screen import GREEN, LIGHT, RED

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, LightSensor, RgbRing, Servo  # noqa: E402

FERMEE = 0  # angles du servomoteur, en degrés : à régler selon le montage
OUVERTE = 90
PAS = 5  # la barrière tourne de 5 degrés à la fois
ATTENTE_MS = 8000  # sans voiture, la barrière se referme
OMBRE = 60  # voiture présente sous 60 % de la lumière habituelle

bouton = KeycapButton()
capteur = LightSensor()
anneau = RgbRing()
barriere = Servo(output=1)

voitures = 0
habituelle = float('nan')  # la lumière sans voiture, mesurée barrière fermée


def afficher(message, couleur):
    ecran.clear()
    ecran.title('PARKING')
    ecran.text(message, color=couleur)
    ecran.subtitle('Voitures : %d' % voitures, color=LIGHT)
    ecran.show()


def voiture_dessous():
    # Sans capteur, la mesure vaut nan et la comparaison est fausse : pas de voiture
    return capteur.light_level() < habituelle * OMBRE / 100


def ouvrir(angle):
    """Lève la barrière depuis cet angle."""
    anneau.fill((0, 255, 0))
    afficher('Passez', GREEN)
    while angle < OUVERTE:
        angle += PAS
        barriere.set_angle(angle)
        sleep_ms(30)


def attendre_passage():
    """Vrai si une voiture est passée, faux si aucune n'est venue."""
    debut = ticks_ms()
    vue = False
    while True:
        if voiture_dessous():
            vue = True
        elif vue:
            return True
        elif ticks_diff(ticks_ms(), debut) > ATTENTE_MS:
            return False
        sleep_ms(50)


def fermer():
    """Baisse la barrière ; elle remonte si une voiture arrive dessous, et la compte."""
    global voitures
    anneau.fill((255, 0, 0))
    afficher('Stop', RED)
    angle = OUVERTE
    while angle > FERMEE:
        if voiture_dessous():
            tone(400, 200)
            ouvrir(angle)
            while voiture_dessous():
                sleep_ms(50)
            voitures += 1
            sleep_ms(500)
            anneau.fill((255, 0, 0))
            afficher('Stop', RED)
            angle = OUVERTE
        angle -= PAS
        barriere.set_angle(angle)
        sleep_ms(30)


try:
    afficher('Appuyer', RED)
    while True:
        # Répéter l'angle et la couleur : un module rebranché les reprend.
        barriere.set_angle(FERMEE)
        anneau.fill((255, 0, 0))
        lumiere = capteur.light_level()
        if lumiere == lumiere:  # faux pour nan : le capteur est débranché
            habituelle = lumiere
        if bouton.was_pressed():
            tone(880, 100)
            ouvrir(FERMEE)
            if attendre_passage():
                voitures += 1
            sleep_ms(500)
            fermer()
            bouton.was_pressed()  # oublier un appui fait pendant le passage
            afficher('Appuyer', RED)
        sleep_ms(100)
finally:
    anneau.clear()
