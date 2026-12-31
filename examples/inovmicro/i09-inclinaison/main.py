"""Fiche I-Novmicro : mesurer l'inclinaison.

D'après la fiche Mesurer l'inclinaison du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Affiche sur l'écran, toutes les 200 ms, l'orientation de la carte et, en dessous, les accélérations
selon les axes X, Y et Z en g (immobile, la norme vaut environ 1 g sous l'effet de la pesanteur ;
à plat, écran vers le haut, Z vaut environ -1 g). Un bip retentit dès que la norme dépasse
`SEUIL_CHOC` (1,5 g). Le haut-parleur est coupé à l'arrêt (Ctrl-C dans la console).

Matériel : l'accéléromètre, l'écran et le haut-parleur de la carte, sur toutes les révisions. Aucun
montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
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
        ecran.title('Inclinaison')
        ecran.text(accelerometre.orientation(), at='CENTER')
        ecran.subtitle(f'X:{x:+.2f}g', f'Y:{y:+.2f}g', f'Z:{z:+.2f}g')
        ecran.show()

        if accelerometre.strength() > SEUIL_CHOC:
            tone(FREQUENCE_BIP, DUREE_BIP_MS)

        sleep_ms(PAUSE_MS)
finally:
    no_tone()
