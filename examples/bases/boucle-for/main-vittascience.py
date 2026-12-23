"""Bases de Python : la boucle for, version en blocs.

Même programme que `main.py`, écrit comme les blocs le régénèrent : un compte à rebours de 5 à 1,
puis un bip.

Matériel : l'écran et le buzzer de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Screen
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()

for nombre in range(5, 0, -1):
    print(str(nombre))
    steami_screen.clear()
    steami_screen.title('Départ dans')
    steami_screen.value(nombre, unit='')
    steami_screen.show()
    utime.sleep(1)
steami_screen.clear()
steami_screen.text('Partez !', at='CENTER')
steami_screen.show()
print('Partez !')
tone(int(880), int(500))
