"""Stockage : une calibration appliquée sans rien faire.

Fait une mesure avec trois classes de `steami` (température, accélération, champ magnétique), puis
affiche l'état des capteurs avec `Steami.print_info()`, qui ajoute `, calibrated` à la ligne d'un
capteur dont la calibration de la zone de configuration est appliquée. Ne modifie rien. Se termine
ensuite.

Les classes de `steami` appliquent la calibration automatiquement, une fois par capteur, à leur
démarrage, même quand la révision est forcée. Sans zone de configuration, ou sans calibration pour
un capteur, les mesures ne changent pas.

Matériel : capteurs de la carte et zone de configuration du DAPLink, aucun montage.

Selon la révision : le capteur de température est le BME280 sur une V1c, le WSEN-HIDS ou le
WSEN-PADS sur une V1a ou une V1b.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from steami import Accelerometer, Magnetometer, Steami, Temperature

temperature = Temperature()
accelerometre = Accelerometer()
magnetometre = Magnetometer()

print('Température :', temperature.read(), '°C')
print('Accélération :', accelerometre.read())
print('Champ magnétique :', magnetometre.read())
Steami.print_info()
