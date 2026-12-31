"""LIS2MDL : la boussole à plat sur l'écran.

Commence par une calibration en 2D (faire tourner la carte à plat sur un tour complet, pendant
environ 25 secondes), puis écrit le cap et sa direction cardinale sur la console série
(`mpremote`), quatre fois par seconde :
  cap_deg,direction
  12.3,N
et dessine une boussole dynamique sur l'écran de la carte avec le composant `compass` de l'écran.
Si un axe n'a pas assez tourné, la console écrit `Un axe n'a pas assez tourné : réinitialiser la
carte et recommencer.` Boucle sans fin : Ctrl-C arrête le programme et vide l'écran.

Matériel : le magnétomètre LIS2MDL (I2C, `0x1E`) sur le bus interne (`Steami.i2c()`) et l'écran
de la carte, aucun montage, sur toutes les révisions.

L'écran est celui de la couche steami : l'OLED SSD1327 sur V1a et V1b, le TFT rond GC9A01 sur V1c.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from lis2mdl import LIS2MDL
from steami import Screen, Steami

# Initialisation du matériel
screen = Screen()
screen.begin()  # alloue tôt le tampon d'image

mag = LIS2MDL(Steami.i2c())
mag.set_continuous(50)
mag.set_heading_filter(0.2)

try:
    # Phase de calibration
    screen.clear()
    screen.title('BOUSSOLE')
    screen.text('Calibration...')
    screen.subtitle('Tourner', 'à plat')
    screen.show()
    sleep_ms(1000)

    print(
        'Faire tourner la carte à plat sur un tour complet pour la calibration, '
        'pendant environ 25 secondes...'
    )
    try:
        mag.calibrate_minmax_2d(samples=1000, delay_ms=20)
    except OSError:
        print('Erreur de lecture : calibration inchangée.')
    else:
        if mag.unturned_axis(flat=True):
            print("Un axe n'a pas assez tourné : réinitialiser la carte et recommencer.")
        else:
            print('Calibration terminée.')

    print('Faire tourner la carte à plat sur un tour complet pour un meilleur résultat.')
    print('cap_deg,direction')

    # Boucle principale de la boussole
    while True:
        cap_deg = mag.heading_flat_only()
        direction = mag.direction_label(cap_deg)

        print('{:.1f},{}'.format(cap_deg, direction))

        # Dessin (entièrement confié au composant boussole de steami_screen)
        screen.clear()
        screen.compass(cap_deg)
        screen.show()

        sleep_ms(250)

except KeyboardInterrupt:
    pass
finally:
    # Nettoyage : vide l'écran à la sortie
    screen.clear()
    screen.show()
