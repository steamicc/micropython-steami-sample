"""Communication : coffre-fort Jacdac.

Le coffre a un code secret de trois chiffres, tiré au hasard. Le bouton rotatif sert de molette :
tourner fait défiler les chiffres de 0 à 9 sur l'écran, et le buzzer fait un petit clic quand
la molette passe sur le bon chiffre. Appuyer sur la molette valide le chiffre ; une erreur
remet le code à zéro. Une fois les trois chiffres trouvés, approcher l'aimant (la clé) du
capteur d'aimant ouvre le coffre : animation verte et mélodie. Un appui sur la molette relance
une partie.

Matériel : les modules Rotary Button, Magnet Sensor et RGB Ring du kit Jacdac A de KittenBot,
branchés sur le connecteur Jacdac de la carte, et un aimant.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.74.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint l'anneau ; Ctrl-] quitte mpremote.
"""

import random
from time import sleep_ms

from steami import Screen, tone
from steami_screen import GREEN, LIGHT, WHITE, YELLOW

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import MagnetSensor, RgbRing, RotaryButton  # noqa: E402

N = 8  # LED de l'anneau du kit A
MELODIE = (523, 659, 784, 1047)  # do, mi, sol, do

molette = RotaryButton()
aimant = MagnetSensor()
anneau = RgbRing()


def attendre(module, nom):
    """Si le module est absent, demande de le brancher ; rend True s'il a fallu attendre."""
    if module.is_connected():
        return False
    ecran.clear()
    ecran.title('COFFRE-FORT')
    ecran.subtitle('Brancher :', nom, color=WHITE)
    ecran.show()
    while not module.is_connected():
        sleep_ms(200)
    return True


def afficher(chiffre, trouves, message):
    ecran.clear()
    ecran.title('COFFRE-FORT')
    etiquette = 'Chiffre ' + str(len(trouves) + 1) if len(trouves) < 3 else 'Code trouvé'
    ecran.value(chiffre, label=etiquette, color=YELLOW)
    code = ' '.join(str(c) for c in trouves) + ' _' * (3 - len(trouves))
    ecran.subtitle('Code : ' + code.strip(), message, color=LIGHT)
    ecran.show()


def afficher_ouvert():
    ecran.clear()
    ecran.face('happy', color=GREEN)
    ecran.subtitle('OUVERT !', color=GREEN)
    ecran.show()


def anneau_molette(position, couleur):
    """Une seule LED allumée, qui tourne avec la molette."""
    for i in range(N):
        anneau.set_pixel(i, couleur if i == position % N else (0, 0, 0))
    anneau.show()


attendre(molette, 'Bouton rotatif')
attendre(aimant, "Capteur d'aimant")
attendre(anneau, 'Anneau de LED')
try:
    while True:
        code = [random.randint(0, 9) for _ in range(3)]
        trouves = []
        precedent = None
        molette.was_pressed()  # oublie un appui fait avant la partie
        while len(trouves) < 3:
            if attendre(molette, 'Bouton rotatif'):
                precedent = None  # redessine l'écran
            position = molette.position()
            if position != position:  # nan : pas de réponse, on relit
                continue
            chiffre = int(position) // 2 % 10  # 2 crans par chiffre
            if chiffre != precedent:
                precedent = chiffre
                if chiffre == code[len(trouves)]:
                    tone(3000, 10)  # le clic du bon chiffre
                anneau_molette(int(position), (255, 160, 0))
                afficher(chiffre, trouves, 'Tourner, appuyer')
            if molette.was_pressed():
                if chiffre == code[len(trouves)]:
                    trouves.append(chiffre)
                    tone(1500, 80)
                else:
                    trouves = []  # erreur : tout est à refaire
                    tone(150, 400)
                    anneau.fill((255, 0, 0))
                    sleep_ms(400)
                precedent = None  # redessine l'écran
            sleep_ms(20)

        afficher(trouves[-1], trouves, 'Approcher la clé')
        aimant.was_detected()  # oublie un aimant passé avant
        while not aimant.was_detected():
            if attendre(aimant, "Capteur d'aimant"):
                afficher(trouves[-1], trouves, 'Approcher la clé')
            sleep_ms(50)

        afficher_ouvert()
        for t, note in enumerate(MELODIE * 2):
            anneau_molette(t, (0, 255, 0))
            tone(note, 120)
            sleep_ms(130)
        anneau.fill((0, 255, 0))
        while not molette.was_pressed():  # un appui relance une partie
            if attendre(molette, 'Bouton rotatif'):
                afficher_ouvert()
            sleep_ms(50)
finally:
    anneau.clear()
