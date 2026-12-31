"""Petit projet : mesurer une vitesse, version en blocs.

Écrit comme les blocs le régénèrent. Chronomètre une main qui avance de 60 cm à 20 cm du capteur,
puis divise la distance par la durée. Sans le record de `main.py`.

Matériel : le télémètre et l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Distance
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_distance = Distance()


def dire(texte):
    steami_screen.clear()
    steami_screen.title('Vitesse')
    steami_screen.text(str(texte), at='CENTER')
    steami_screen.show()


def attendre(ligne):
    distance = steami_distance.read()
    while distance < 0 or distance > ligne:
        distance = steami_distance.read()


def attendre_libre():
    distance = steami_distance.read()
    if distance > 0 and distance < 600:
        dire('Reculer')
    while distance > 0 and distance < 600:
        distance = steami_distance.read()


while True:
    attendre_libre()
    dire('Approcher')
    attendre(600)
    debut = utime.ticks_ms()
    attendre(200)
    duree = utime.ticks_diff(utime.ticks_ms(), debut)
    if duree < 350:
        dire('Trop vite')
    else:
        vitesse = round(400 / duree, 2)
        print(str(vitesse) + ' m/s, en ' + str(duree) + ' ms')
        steami_screen.clear()
        steami_screen.title('Vitesse')
        steami_screen.value(vitesse, unit='m/s')
        steami_screen.show()
    utime.sleep(3)
