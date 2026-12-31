"""Télémètre : la jauge de distance sur l'écran.

Une jauge ronde montre la proximité du plus proche objet, comme un radar de recul : vide à 1 m
(1000 mm), pleine quand l'objet touche le capteur. Plus l'objet est proche, plus l'arc est long et
clair : gris, puis clair au-delà de 400 mm de proximité (1000 mm moins la distance), puis rouge
au-delà de 700 mm. La distance s'écrit au centre, avec `Proximité` dessous.

Au-delà de 1000 mm, ou quand le capteur ne donne rien (distance 0), la jauge reste vide et
l'écran affiche `----` mm et `Hors de portée`.

Matériel : le télémètre VL53L1X, monté sur le bus I2C interne de toutes les révisions, et l'écran
de la carte (SSD1327 128x128 sur V1a et V1b, GC9A01 rond 240x240 sur V1c). Aucun montage.

`steami.Screen` s'adapte à l'écran trouvé. `gauge()` vient en premier : le titre et la valeur se
dessinent par-dessus l'arc. `begin()` de l'écran vient en premier dans le programme : l'image de
l'écran demande un gros bloc de mémoire, plus facile à obtenir tant que la mémoire est libre.

Ctrl-C arrête le programme et efface l'écran.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Distance, Screen
from steami_screen import DARK, GRAY, LIGHT, RED

# === Constantes ===
DISTANCE_MAX_MM = 1000

# === Écran ===
ecran = Screen()
ecran.begin()  # réserve l'image en mémoire, au début du programme

# === Capteur ===
distance = Distance()
if not distance.begin():
    print('VL53L1X absent :', distance.error())  # un SystemExit n'afficherait rien
    raise SystemExit


def calculer_affichage(mesure):
    """Rend (proximité, couleur) d'après la distance, ou (None, None) hors de portée."""
    # Mesure négative : le capteur ne voit rien à portée.
    if mesure < 0 or mesure > DISTANCE_MAX_MM:
        return None, None
    proximite = DISTANCE_MAX_MM - mesure
    if proximite > 700:
        couleur = RED
    elif proximite > 400:
        couleur = LIGHT
    else:
        couleur = GRAY
    return proximite, couleur


try:
    while True:
        mesure = distance.read()

        ecran.clear()

        proximite, couleur = calculer_affichage(mesure)

        # La jauge d'abord, pour que le titre et la valeur se dessinent par-dessus l'arc
        if proximite is None:
            ecran.gauge(0, min_val=0, max_val=DISTANCE_MAX_MM, color=DARK)
        else:
            ecran.gauge(proximite, min_val=0, max_val=DISTANCE_MAX_MM, color=couleur)

        ecran.title('RADAR')

        if proximite is None:
            ecran.value('----', unit='mm')
            ecran.subtitle('Hors de portée')
        else:
            ecran.value(str(mesure), unit='mm')
            ecran.subtitle('Proximité')

        ecran.show()
        sleep_ms(50)

except KeyboardInterrupt:
    pass

finally:
    ecran.clear()
    ecran.show()
