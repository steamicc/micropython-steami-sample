"""Accéléromètre : le niveau à bulle.

Une bulle se déplace sur l'écran selon l'inclinaison de la carte. Quand la carte est parfaitement
à plat, la bulle se place au centre et le fond de l'écran s'éclaircit. Un viseur en croix et un
carré marquent le centre. Au démarrage, la carte doit être posée à plat et immobile : le programme
moyenne 20 mesures pour compenser le biais de l'accéléromètre. La console série (`mpremote`)
écrit alors le décalage mesuré :
  Décalage : ax=0.012 g, ay=-0.004 g
Boucle sans fin : Ctrl-C arrête le programme, efface l'écran et met l'accéléromètre en veille.

Matériel : l'accéléromètre ISM330DL de la carte (bus I2C interne, `0x6B`) et l'écran, sur toutes
les révisions. Aucun montage.

Selon la révision : GC9A01 rond couleur de 240 px sur une V1c, SSD1327 rond de 128 px à 16
niveaux de gris sur une V1a ou une V1b. Le dessin est donné pour 128 px et mis à l'échelle avec
`ecran.u()`.

L'écran est créé avant l'accéléromètre, au début du programme : l'image demande un grand bloc de
mémoire.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from ism330dl import ISM330DL
from machine import I2C
from steami import Screen
from steami_screen import BLACK, WHITE

# --- Initialisation du matériel ---

ecran = Screen()
ecran.begin()  # réserve l'image en mémoire, au début du programme

i2c = I2C('I2CINT')
imu = ISM330DL(i2c)

# Dimensions et physique (8, 50 et 20 sont des longueurs en pixels d'un écran de 128 px)
TAILLE_ECRAN = ecran.width
CENTRE_X, CENTRE_Y = ecran.center
RAYON_BULLE = ecran.u(8)

# Distance maximale que la bulle peut parcourir depuis le centre
DECALAGE_MAX = ecran.u(50)

# Demi-longueur des bras du viseur
DEMI_VISEUR = ecran.u(20)

# Écart entre la bulle et le carré central
ECART_CIBLE = ecran.u(2)

# Épaisseur du trait : 1 px sur 128 px, 2 px sur 240 px
TRAIT = ecran.k

# Inclinaison (en g) en dessous de laquelle la carte est considérée à plat
SEUIL_A_PLAT = 0.05

# Calibration du zéro : nombre de mesures moyennées au démarrage
NB_MESURES_ZERO = 20
PAUSE_ZERO_MS = 50

# Couleurs (RVB ; niveau de gris 4 sur 15 sur le SSD1327 quand la carte est à plat)
FOND_INCLINE = BLACK
FOND_A_PLAT = (68, 68, 68)
AVANT_PLAN = WHITE

# Pause entre deux images
PAUSE_MS = 20


# --- Calibration du zéro ---
# Moyenne de plusieurs mesures pour compenser le biais de la carte au repos.
# La carte doit être posée à plat pendant cette phase.

print('=======================')
print('    Niveau à bulle     ')
print('=======================')
print('Calibration... garder la carte à plat et immobile.')

zero_ax, zero_ay = 0.0, 0.0
for _ in range(NB_MESURES_ZERO):
    ax, ay, _az = imu.acceleration_g()
    zero_ax += ax
    zero_ay += ay
    sleep_ms(PAUSE_ZERO_MS)
zero_ax /= NB_MESURES_ZERO
zero_ay /= NB_MESURES_ZERO
print('Décalage : ax={:.3f} g, ay={:.3f} g'.format(zero_ax, zero_ay))

print('Incliner la carte pour déplacer la bulle.')
print('Ctrl-C pour arrêter.')

try:
    while True:
        # Accélération en g, moins le biais mesuré au démarrage
        brut_ax, brut_ay, _az = imu.acceleration_g()
        ax = brut_ax - zero_ax
        ay = brut_ay - zero_ay

        # Détection « à plat » : les axes X et Y sont tous deux proches de 0 g
        a_plat = abs(ax) < SEUIL_A_PLAT and abs(ay) < SEUIL_A_PLAT

        fond = FOND_A_PLAT if a_plat else FOND_INCLINE

        # Accélération -> décalage en pixels
        # L'accélération est limitée à 1 g pour que la bulle ne sorte pas de l'écran
        ax_limite = max(-1.0, min(1.0, ax))
        ay_limite = max(-1.0, min(1.0, ay))

        # Axes : X et Y sont échangés pour suivre l'orientation physique de l'écran.
        # Le signe moins sur `ay` inverse l'axe : l'indicateur se comporte comme une vraie
        # bulle d'air, qui monte vers le point le plus haut.
        decalage_x = int(-ay_limite * DECALAGE_MAX)
        decalage_y = int(ax_limite * DECALAGE_MAX)

        bulle_x = CENTRE_X + decalage_x
        bulle_y = CENTRE_Y + decalage_y

        bulle_x = max(RAYON_BULLE, min(TAILLE_ECRAN - 1 - RAYON_BULLE, bulle_x))
        bulle_y = max(RAYON_BULLE, min(TAILLE_ECRAN - 1 - RAYON_BULLE, bulle_y))

        # Dessin
        ecran.clear(fond)

        # Le viseur (repère de référence)
        ecran.rect(CENTRE_X - DEMI_VISEUR, CENTRE_Y, 2 * DEMI_VISEUR, TRAIT, AVANT_PLAN, fill=True)
        ecran.rect(CENTRE_X, CENTRE_Y - DEMI_VISEUR, TRAIT, 2 * DEMI_VISEUR, AVANT_PLAN, fill=True)

        # Le carré central (zone cible), de TRAIT px d'épaisseur
        demi = RAYON_BULLE + ECART_CIBLE
        for i in range(TRAIT):
            ecran.rect(
                CENTRE_X - demi + i,
                CENTRE_Y - demi + i,
                2 * (demi - i),
                2 * (demi - i),
                AVANT_PLAN,
            )

        # La bulle
        ecran.circle(bulle_x, bulle_y, RAYON_BULLE, AVANT_PLAN, fill=True)

        ecran.show()
        sleep_ms(PAUSE_MS)

except KeyboardInterrupt:
    print('\nNiveau à bulle arrêté.')
finally:
    # Nettoyage : écran vide et accéléromètre en veille, pour économiser la batterie
    ecran.clear()
    ecran.show()
    imu.power_off()
