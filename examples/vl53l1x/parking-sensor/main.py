"""Télémètre : le radar de recul.

Le buzzer bipe de plus en plus vite quand un objet s'approche, comme le radar de recul d'une
voiture. La pause entre deux bips va de 700 ms (objet à 200 mm) à 10 ms (objet à 10 mm). Au-delà
de 200 mm, ou quand le capteur ne voit rien (distance 0), le buzzer reste muet. La console série
(`mpremote`) écrit chaque mesure :
  Distance : 87 mm
Ctrl-C arrête le programme, et le buzzer est alors coupé.

Matériel : le télémètre VL53L1X, monté sur le bus I2C interne de toutes les révisions, et le
buzzer de la carte. Aucun montage. Si le capteur ne répond pas, le programme l'écrit et s'arrête.

Chaque bip est un `tone()` de 20 ms : il s'arrête tout seul, sans bloquer, et le capteur continue
d'être lu entre deux bips. Le programme lit donc le pilote `VL53L1X` directement
(`data_ready()` dit si une mesure est prête) plutôt que la classe `Distance` de la couche steami,
dont `read()` attend la mesure.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

from steami import Steami, no_tone, tone
from vl53l1x import VL53L1X

DISTANCE_MIN_MM = 10
DISTANCE_MAX_MM = 200
PAUSE_MIN_MS = 10
PAUSE_MAX_MS = 700
DUREE_BIP_MS = 20
FREQUENCE_BIP_HZ = 1600


def pause_entre_bips_ms(distance):
    """Pause entre deux bips : plus l'objet est proche, plus elle est courte."""
    distance = max(DISTANCE_MIN_MM, min(DISTANCE_MAX_MM, distance))
    return (distance - DISTANCE_MIN_MM) * (PAUSE_MAX_MS - PAUSE_MIN_MS) // (
        DISTANCE_MAX_MM - DISTANCE_MIN_MM
    ) + PAUSE_MIN_MS


no_tone()

try:
    capteur = VL53L1X(Steami.i2c())  # le bus interne de la carte
except OSError:
    capteur = None

if capteur is None:
    print('VL53L1X absent. Vérifier le bus I2C interne.')
    raise SystemExit

capteur.start_ranging()
print('VL53L1X : radar de recul')

# Comme si le dernier bip était ancien : le premier bip vient tout de suite.
dernier_bip_ms = ticks_add(ticks_ms(), -PAUSE_MAX_MS)

try:
    while True:
        if not capteur.data_ready():
            sleep_ms(20)
            continue

        distance = capteur.distance_mm()
        print('Distance : {} mm'.format(distance))

        # Rien à portée : rester muet.
        if distance == 0 or distance > DISTANCE_MAX_MM:
            no_tone()
            sleep_ms(50)
            continue

        if ticks_diff(ticks_ms(), dernier_bip_ms) >= pause_entre_bips_ms(distance):
            tone(FREQUENCE_BIP_HZ, DUREE_BIP_MS)
            dernier_bip_ms = ticks_ms()

except KeyboardInterrupt:
    pass

finally:
    no_tone()
