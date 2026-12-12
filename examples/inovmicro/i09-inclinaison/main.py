"""Fiche I-Novmicro : mesurer l'inclinaison.

D'après la fiche Mesurer l'inclinaison du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Affiche sur l'écran, toutes les 200 ms, l'orientation de la carte en titre et les accélérations
selon les axes X, Y et Z en g (immobile, la norme vaut environ 1 g sous l'effet de la pesanteur ;
à plat, écran vers le haut, Z vaut environ -1 g). Un bip retentit dès que la norme dépasse
`SEUIL_CHOC` (1,5 g). Le haut-parleur est coupé à l'arrêt (Ctrl-C avec `mpremote`).

Matériel : l'accéléromètre, l'écran et le haut-parleur de la carte, sur toutes les révisions. Aucun
montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . run main.py`.
"""

from time import sleep_ms

from steami import Accelerometer, Screen, no_tone, tone

SEUIL_CHOC = 1.5
FREQUENCE_BIP = 880
DUREE_BIP_MS = 80
PAUSE_MS = 200

ecran = Screen()
ecran.begin()
accelerometre = Accelerometer()
accelerometre.begin()

try:
    while True:
        x, y, z = accelerometre.read()

        ecran.clear()
        ecran.title(accelerometre.orientation())
        ecran.text(f'X:{x:+.2f}g', at='NW')
        ecran.text(f'Y:{y:+.2f}g', at='W')
        ecran.text(f'Z:{z:+.2f}g', at='SW')
        ecran.show()

        if accelerometre.strength() > SEUIL_CHOC:
            tone(FREQUENCE_BIP, DUREE_BIP_MS)

        sleep_ms(PAUSE_MS)
finally:
    no_tone()
