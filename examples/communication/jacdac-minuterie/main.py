"""Communication : minuterie d'escalier Jacdac.

La lumière qui s'éteint toute seule, comme dans une cage d'escalier. Un appui sur le bouton carré
allume la lampe ; le curseur règle la durée, de 5 à 60 secondes, et les LED jaunes de l'anneau
montrent le temps qui reste. Un nouvel appui repart pour toute la durée. S'il fait déjà jour, le
capteur de lumière le voit et la lampe reste éteinte : c'est de l'énergie économisée.

Matériel : les modules Keycap Button, Slider, Light Sensor et RGB Ring du kit Jacdac A de
KittenBot, le module Relay du kit B, et une petite lampe avec sa pile. Tourner le capteur
de lumière vers la fenêtre.

Danger : le relais accepte 5 V et 1 A au plus. Ne jamais y brancher une lampe du secteur, ni rien
qui se branche sur une prise.

Alimentation : brancher aussi le module Power du kit B, avec son chargeur. Le connecteur de la
carte ne fournit pas assez de courant pour le relais.

Pas encore essayé avec les vrais modules.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.85.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, éteint la lampe et l'anneau ; Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

from steami import Screen, tone
from steami_screen import LIGHT, WHITE, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import KeycapButton, LightSensor, Relay, RgbRing, Slider  # noqa: E402

N = 8  # LED de l'anneau du kit A
DUREE_MIN = 5  # secondes, curseur en bas
DUREE_MAX = 60  # secondes, curseur en haut
JOUR = 50  # %, au-dessus il fait jour

bouton = KeycapButton()
curseur = Slider()
capteur = LightSensor()
lampe = Relay()
anneau = RgbRing()

duree = 20


def lire_duree():
    """La durée choisie, en secondes ; sans curseur, elle ne change pas."""
    position = curseur.position()
    if position == position:  # faux pour nan
        return DUREE_MIN + int(position * (DUREE_MAX - DUREE_MIN) / 100)
    return duree


def afficher(message, couleur, conseil):
    ecran.clear()
    ecran.title('MINUTERIE')
    ecran.text(message, color=couleur, scale=2)
    ecran.subtitle(conseil, color=LIGHT)
    ecran.show()


def montrer(reste_ms):
    """Une LED par huitième du temps qui reste."""
    allumees = (reste_ms * N + duree * 1000 - 1) // (duree * 1000)
    for i in range(N):
        anneau.set_pixel(i, (255, 160, 0) if i < allumees else (0, 0, 0))
    anneau.show()


def eclairer():
    """Allume la lampe pendant la durée choisie ; un appui repart de zéro."""
    global duree
    fin = ticks_add(ticks_ms(), duree * 1000)
    montre = -1  # les secondes que l'écran montre
    while True:
        if bouton.was_pressed():
            tone(880, 60)
            duree = lire_duree()
            fin = ticks_add(ticks_ms(), duree * 1000)
        reste_ms = ticks_diff(fin, ticks_ms())
        if reste_ms <= 0:
            break
        # Un relais qui redémarre s'ouvre : le refermer.
        if not lampe.is_on():
            lampe.on()
        montrer(reste_ms)
        secondes = (reste_ms + 999) // 1000
        if secondes != montre:
            montre = secondes
            afficher('%d s' % secondes, YELLOW, 'Appuyer : encore')
        sleep_ms(100)
    lampe.off()
    anneau.clear()


try:
    lampe.off()
    anneau.clear()
    montree = -1  # la durée que l'écran montre
    while True:
        duree = lire_duree()
        if duree != montree:
            montree = duree
            afficher('%d s' % duree, WHITE, 'Appuyer : allumer')
        if bouton.was_pressed():
            montree = -1
            if capteur.light_level() > JOUR:  # faux pour nan : sans capteur, allumer
                tone(300, 200)
                afficher('JOUR', WHITE, 'Lampe inutile')
                sleep_ms(1500)
            else:
                tone(880, 60)
                eclairer()
        sleep_ms(100)
finally:
    lampe.off()
    anneau.clear()
