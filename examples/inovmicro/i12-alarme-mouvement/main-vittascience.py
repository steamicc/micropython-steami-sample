"""Fiche I-Novmicro : fabriquer une alarme de mouvement, version en blocs Vittascience.

D'après la fiche Fabriquer une alarme de mouvement du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : MENU arme et désarme l'alarme
avec une seconde d'attente, qui sonne en cas de présence à moins de 200 mm ou de variation
d'accélération supérieure à `SEUIL_MOUVEMENT` (0,3 g), sans compter la première mesure après
l'armement. Le haut-parleur est coupé à l'arrêt (Ctrl-C).

Matériel : le bouton MENU, le capteur de proximité, l'accéléromètre et le haut-parleur de la carte,
sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Accelerometer
from steami import Buttons
from steami import Proximity
from steami import no_tone
from steami import tone
import math
import utime

steami_accelerometer = Accelerometer()
steami_buttons = Buttons()
steami_proximity = Proximity()

SEUIL_MOUVEMENT = 0.3


def sonner_alarme(raison):
    print(str(raison))
    tone(int(2000), int(500))
    utime.sleep_ms(500)


print('Alarme prête. Appuyer sur MENU pour armer ou désarmer.')
alarme_armee = False
premiere_mesure = True
x_avant = 0
y_avant = 0
z_avant = 0
try:
    while True:
        if steami_buttons.was_pressed('MENU'):
            alarme_armee = not alarme_armee
            premiere_mesure = True
            if alarme_armee:
                print('Alarme ARMÉE')
            else:
                print('Alarme DÉSARMÉE')
            utime.sleep_ms(1000)
        x = steami_accelerometer.x()
        y = steami_accelerometer.y()
        z = steami_accelerometer.z()
        if premiere_mesure:
            variation = 0
            premiere_mesure = False
        else:
            variation = math.fabs(x - x_avant)
            variation = variation + math.fabs(y - y_avant)
            variation = variation + math.fabs(z - z_avant)
        x_avant = x
        y_avant = y
        z_avant = z
        if alarme_armee:
            if steami_proximity.is_near(200):
                sonner_alarme('Présence détectée !')
            elif variation > SEUIL_MOUVEMENT:
                sonner_alarme('Mouvement détecté !')
        utime.sleep_ms(200)
finally:
    no_tone()
