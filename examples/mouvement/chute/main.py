"""Mouvement : détecter une chute.

Joue un la (880 Hz, 300 ms) sur le buzzer quand l'accéléromètre détecte une chute libre
(`is_falling()`). Le son ne bloque pas : le test continue, et la note est relancée tant que la
chute dure. Pour l'essayer, lancer la carte en l'air et la rattraper. Boucle sans fin : Ctrl-C
pour arrêter.

C'est le programme en blocs de la page Mouvement du wiki, écrit comme les blocs le régénèrent.

Matériel : l'IMU ISM330DL (I2C, `0x6B`) et le buzzer de la carte, aucun montage. Même programme sur
toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from steami import Accelerometer
from steami import tone

steami_accelerometer = Accelerometer()

while True:
    if steami_accelerometer.is_falling():
        tone(int(880), int(300))
