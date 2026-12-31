"""Mouvement : accéléromètre et gyroscope.

Affiche toutes les 200 ms l'accélération (en g) et la vitesse de rotation (en °/s) sur les trois
axes, et « Secousse ! » quand l'accélération dépasse 2 g. Carte posée à plat, écran vers le haut,
z vaut environ -1 g et la rotation reste proche de 0. Boucle sans fin : Ctrl-C pour arrêter.

Matériel : l'IMU ISM330DL de la carte (I2C, `0x6B`), aucun montage. Même programme sur toutes les
révisions. Si le capteur ne répond pas, le programme l'affiche au démarrage et les lectures valent
`nan`.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Accelerometer, Gyroscope

accelerometre = Accelerometer()
gyroscope = Gyroscope()

if not accelerometre.begin():
    print("Pas d'accéléromètre :", accelerometre.error())

while True:
    a = accelerometre.read()
    r = gyroscope.read()
    print(
        'a = {:+.2f} {:+.2f} {:+.2f} g   rotation = {:+.0f} {:+.0f} {:+.0f} °/s'.format(
            a.x, a.y, a.z, r.x, r.y, r.z
        )
    )
    if accelerometre.is_shaken():
        print('Secousse !')
    sleep_ms(200)
