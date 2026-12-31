"""Communication : 1, 2, 3, soleil Jacdac.

Le jeu de la cour de récréation, avec une molette. Quand l'anneau de LED est vert, tourner le
bouton rotatif fait avancer : chaque cran compte, dans un sens comme dans l'autre, et la jauge
de l'écran se remplit. L'anneau passe à l'orange, puis au rouge : il faut alors lâcher la
molette. Un seul cran au rouge renvoie au départ. Arriver au bout de la jauge (60 crans, trois
tours) gagne. Les durées du vert et du rouge changent à chaque fois. Un appui sur la molette
relance une partie.

Matériel : les modules Rotary Button et RGB Ring du kit Jacdac A de KittenBot, branchés sur le
connecteur Jacdac de la carte.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint l'anneau ; Ctrl-] quitte mpremote.
"""

import random
from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

from steami import Screen, tone
from steami_screen import GREEN, RED, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import RgbRing, RotaryButton  # noqa: E402

ARRIVEE = 60  # crans pour gagner

molette = RotaryButton()
anneau = RgbRing()


def attendre(module, nom):
    """Si le module est absent, demande de le brancher ; rend True s'il a fallu attendre."""
    if module.is_connected():
        return False
    ecran.clear()
    ecran.title('SOLEIL')
    ecran.subtitle('Brancher :', nom, color=WHITE)
    ecran.show()
    while not module.is_connected():
        sleep_ms(200)
    return True


def afficher(avance, feu):
    ecran.clear()
    ecran.gauge(avance, 0, ARRIVEE, color=GREEN if feu == 'VERT' else RED)
    ecran.text(feu, 'CENTER', WHITE, 2 if ecran.width > 128 else 1)
    ecran.show()


def afficher_gagne():
    ecran.clear()
    ecran.face('happy', color=GREEN)
    ecran.subtitle('GAGNÉ !', color=GREEN)
    ecran.show()


def crans_tournes(avant):
    """Rend (crans tournés depuis `avant`, position actuelle) ; 0 si la molette est absente."""
    maintenant = molette.position()
    if maintenant != maintenant or avant != avant:
        return 0, maintenant
    return abs(maintenant - avant), maintenant


attendre(molette, 'Bouton rotatif')
attendre(anneau, 'Anneau de LED')
try:
    while True:
        avance = 0
        position = molette.position()
        while avance < ARRIVEE:
            if attendre(molette, 'Bouton rotatif'):
                position = molette.position()
            # Vert : chaque cran fait avancer.
            anneau.fill((0, 255, 0))
            afficher(avance, 'VERT')
            fin = ticks_add(ticks_ms(), random.randint(1500, 4000))
            while ticks_diff(fin, ticks_ms()) > 0 and avance < ARRIVEE:
                crans, position = crans_tournes(position)
                if crans:
                    avance = min(ARRIVEE, avance + crans)
                    afficher(avance, 'VERT')
                sleep_ms(30)
            if avance >= ARRIVEE:
                break
            # Orange : le temps de lâcher la molette.
            anneau.fill((255, 100, 0))
            sleep_ms(600)
            position = molette.position()
            # Rouge : un seul cran renvoie au départ.
            anneau.fill((255, 0, 0))
            afficher(avance, 'ROUGE')
            fin = ticks_add(ticks_ms(), random.randint(1500, 3500))
            while ticks_diff(fin, ticks_ms()) > 0:
                crans, position = crans_tournes(position)
                if crans:
                    avance = 0
                    tone(150, 500)
                    afficher(avance, 'BOUGÉ !')
                    sleep_ms(1500)
                    position = molette.position()  # oublier les crans de la pause
                    break
                sleep_ms(30)
        afficher_gagne()
        for note in (523, 659, 784, 1047):
            tone(note, 150)
            sleep_ms(160)
        molette.was_pressed()
        while not molette.was_pressed():
            if attendre(molette, 'Bouton rotatif'):
                afficher_gagne()
            sleep_ms(50)
finally:
    anneau.clear()
