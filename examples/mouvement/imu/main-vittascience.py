"""Mouvement : accélération, version en blocs Vittascience.

Affiche sur l'écran l'accélération sur l'axe z (en g, deux décimales) sous le titre
`Accélération`, avec l'orientation de la carte en sous-titre, et écrit l'orientation dans la
console, deux fois par seconde. Boucle sans fin : Ctrl-C pour arrêter.

C'est le programme en blocs de la page Mouvement du wiki, écrit comme les blocs le régénèrent ;
`main.py` est la version complète (trois axes, gyroscope, secousse).

Matériel : l'IMU ISM330DL (I2C, `0x6B`) et l'écran de la carte, aucun montage. Même programme sur
toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Screen
from steami import Accelerometer
import utime

steami_screen = Screen()
steami_screen.begin()
steami_accelerometer = Accelerometer()

while True:
    steami_screen.clear()
    steami_screen.title('Accélération')
    steami_screen.value(round(steami_accelerometer.z(), 2), unit='g')
    steami_screen.subtitle(*str(steami_accelerometer.orientation()).split('\n'))
    steami_screen.show()
    print(steami_accelerometer.orientation())
    utime.sleep_ms(500)
