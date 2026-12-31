"""Petit projet : une respiration guidée, version en blocs.

Écrit comme les blocs le régénèrent. Un cercle grandit pendant qu'on inspire, s'arrête, puis
rétrécit pendant qu'on souffle. Sans la pause de `main.py`.

Matériel : l'écran de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()


def dessiner(texte, rayon):
    steami_screen.clear()
    steami_screen.circle(
        steami_screen.u(64),
        steami_screen.u(64),
        steami_screen.u(rayon),
        color=(85, 85, 255),
        fill=True,
    )
    steami_screen.text(str(texte), at='CENTER')
    steami_screen.show()


while True:
    for rayon in range(20, 58, 1):
        dessiner('Inspire', rayon)
        utime.sleep_ms(60)
    dessiner('Bloque', 57)
    utime.sleep(2)
    for rayon in range(57, 19, -1):
        dessiner('Souffle', rayon)
        utime.sleep_ms(110)
