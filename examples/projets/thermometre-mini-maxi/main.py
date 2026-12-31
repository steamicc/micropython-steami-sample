"""Petit projet : un thermomètre mini-maxi.

Garde la température la plus basse et la plus haute depuis le départ, comme les thermomètres de
jardin. Sur le cadran, l'aiguille blanche suit la mesure, la bleue marque le minimum, la rouge le
maximum. A les ramène à la mesure du moment.

La console écrit une ligne par mesure, avec un nom devant chaque nombre : l'onglet Courbes de
STeaMi Python les trace.

Pour aller plus loin : enregistrer le minimum et le maximum de chaque jour dans le fichier du
disque USB, avec `UsbFile`.

Matériel : le capteur de température, l'écran et le bouton A de la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from math import cos, isnan, radians, sin
from time import sleep_ms

from steami import Buttons, Screen, Temperature
from steami_screen import BLUE, GRAY, RED, WHITE

BAS = -10  # °C, à gauche du cadran
HAUT = 50  # °C, à droite

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()
capteur = Temperature()
capteur.begin()
cx, cy = ecran.center
r = ecran.radius


def direction(temperature):
    """Le cosinus et le sinus de l'angle d'une température sur le cadran."""
    part = (min(max(temperature, BAS), HAUT) - BAS) / (HAUT - BAS)
    angle = radians(150 + 240 * part)
    return cos(angle), sin(angle)


def aiguille(temperature, longueur, couleur):
    c, s = direction(temperature)
    largeur = r // 20
    ecran.triangle(
        int(cx - s * largeur),
        int(cy + c * largeur),
        int(cx + s * largeur),
        int(cy - c * largeur),
        int(cx + c * longueur * r),
        int(cy + s * longueur * r),
        couleur,
        fill=True,
    )


def graduations():
    for degres in range(BAS, HAUT + 1, 10):
        c, s = direction(degres)
        ecran.line(
            int(cx + 0.88 * r * c),
            int(cy + 0.88 * r * s),
            int(cx + 0.97 * r * c),
            int(cy + 0.97 * r * s),
            GRAY,
        )
        texte = str(degres)
        x = int(cx + 0.74 * r * c) - ecran.text_width(texte) // 2
        y = int(cy + 0.74 * r * s) - ecran.text_height() // 2
        ecran.text(texte, at=(x, y), color=GRAY)


def afficher_panne():
    print('Le capteur ne répond pas')
    ecran.clear()
    ecran.text('Pas de mesure')
    ecran.show()


mini = maxi = capteur.read()

while True:
    temperature = capteur.read()
    if isnan(temperature):  # le capteur ne répond pas, réessayer
        afficher_panne()
        sleep_ms(500)
        continue
    # Sans mesure au départ, le minimum et le maximum commencent ici
    if boutons.was_pressed('A') or isnan(mini):
        mini = maxi = temperature
    mini = min(mini, temperature)
    maxi = max(maxi, temperature)
    print('temp:', round(temperature, 1), 'mini:', round(mini, 1), 'maxi:', round(maxi, 1))

    ecran.clear()
    graduations()
    aiguille(mini, 0.55, BLUE)
    aiguille(maxi, 0.55, RED)
    aiguille(temperature, 0.6, WHITE)
    ecran.circle(cx, cy, r // 14, WHITE, fill=True)
    mesure = round(temperature, 1) + 0.0  # + 0.0 : pour écrire 0.0, et non -0.0
    ecran.subtitle(str(mesure) + ' C', str(round(mini)) + ' / ' + str(round(maxi)))
    ecran.show()
    sleep_ms(500)
