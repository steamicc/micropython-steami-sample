"""Fiche I-Novmicro : fabriquer un thérémine.

D'après la fiche Fabriquer un thérémine du wiki du LAB (I-Novmicro #2),
adaptée de Let's STEAM, CC BY-SA 4.0.

Un thérémine sans contact : la distance de la main devant le capteur (entre 50 mm et 500 mm)
fait varier la hauteur de la note jouée par le buzzer, du La 4 (440 Hz) au La 5 (880 Hz). Hors
de cette plage (ou sans cible devant le capteur), le buzzer reste silencieux. Le son est coupé
quand le programme s'arrête (Ctrl-C dans la console).

Matériel : le capteur de distance et le buzzer de la carte, sur toutes les révisions.
Aucun montage.

`tone(frequence)` est appelée sans durée (0 par défaut) : la note joue en continu et change
de hauteur sans coupure à chaque mesure, jusqu'à la note suivante ou jusqu'à `no_tone()`.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Distance, no_tone, tone

DIST_MIN = 50  # mm : en dessous, silence, trop proche
DIST_MAX = 500  # mm : au-dessus, silence, trop loin
FREQ_MIN = 440  # Hz : La 4
FREQ_MAX = 880  # Hz : La 5, une octave au-dessus

capteur = Distance()


def map_val(val, in_min, in_max, out_min, out_max):
    """Convertit val de la plage [in_min, in_max] vers [out_min, out_max]."""
    rapport = (val - in_min) / (in_max - in_min)
    return int(out_min + rapport * (out_max - out_min))


print('Thérémine prêt. Bougez la main devant le capteur !')

try:
    while True:
        distance = capteur.read()
        if DIST_MIN <= distance <= DIST_MAX:
            frequence = map_val(distance, DIST_MIN, DIST_MAX, FREQ_MIN, FREQ_MAX)
            tone(frequence)
        else:
            no_tone()
        sleep_ms(30)
finally:
    no_tone()
