"""WSEN-HIDS : l'alarme d'humidité.

Fait sonner le buzzer de la carte quand l'humidité de l'air dépasse un seuil de risque de
moisissure (70 %RH). Le capteur mesure en continu à 1 Hz. La console série (`mpremote`) écrit
chaque seconde :
  T = 23.48 C  |  H = 45.1 %
Au-dessus du seuil, elle écrit en plus `Attention : humidité trop haute (risque de moisissure).`
et le buzzer fait deux bips ; `tone()` arrête chaque bip tout seul, sans bloquer. Boucle sans fin :
Ctrl-C arrête le programme, coupe le buzzer et met le capteur en veille.

Matériel : le WSEN-HIDS (I2C, `0x5F`), présent sur V1a et V1b seulement (la V1c a un BME280 à la
place), sur le bus interne (`Steami.i2c()`), et le buzzer, aucun montage. Si le capteur ne répond
pas, le programme l'écrit et s'arrête.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Steami, no_tone, tone
from wsen_hids import WSEN_HIDS

SEUIL_HUMIDITE = 70.0  # %RH : risque de moisissure au-dessus


def bipper():
    tone(1500, 200)
    sleep_ms(300)
    tone(1500, 200)


try:
    capteur = WSEN_HIDS(Steami.i2c())
except OSError:
    capteur = None

if capteur is None:
    print("WSEN-HIDS non détecté : vérifier le câblage et l'adresse I2C.")
    raise SystemExit

capteur.set_continuous(WSEN_HIDS.ODR_1_HZ)
print("Alerte d'humidité lancée.")

try:
    while True:
        if not capteur.data_ready():
            sleep_ms(10)
            continue

        humidite, temperature = capteur.read()

        print('T = {:.2f} C  |  H = {:.1f} %'.format(temperature, humidite))

        if humidite > SEUIL_HUMIDITE:
            print('Attention : humidité trop haute (risque de moisissure).')
            bipper()

        # Attend la prochaine mesure à 1 Hz. L'attente de 10 ms ci-dessus ne sert que pour la
        # dernière fraction de seconde avant le prochain drapeau de données prêtes.
        sleep_ms(1000)

except KeyboardInterrupt:
    pass
finally:
    no_tone()
    capteur.power_off()
