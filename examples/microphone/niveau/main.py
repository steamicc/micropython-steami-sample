"""Microphone : niveau sonore.

Affiche sur l'écran le niveau sonore en dB, arrondi, sous le titre `Son`, et l'écrit dans la
console avec ses décimales, deux fois par seconde. Boucle sans fin : Ctrl-C pour arrêter.

C'est le programme en blocs de la page Microphone du wiki, écrit comme les blocs le régénèrent.

Matériel : le microphone IMP34DT05 et l'écran de la carte, aucun montage. Même programme sur
toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami import Microphone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_microphone = Microphone()

while True:
    steami_screen.clear()
    steami_screen.title('Son')
    niveau = steami_microphone.read()
    if niveau > 0:
        steami_screen.value(round(niveau), unit='dB')
    else:
        steami_screen.text('Pas de son', at='CENTER')
    steami_screen.show()
    print(str(niveau))
    utime.sleep_ms(500)
