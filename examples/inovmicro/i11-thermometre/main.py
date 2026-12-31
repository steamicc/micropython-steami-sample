"""Fiche I-Novmicro : afficher un thermomètre très lisible.

D'après la fiche Afficher un thermomètre très lisible du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Mesure la température toutes les 500 ms et l'affiche à l'écran sous forme d'une jauge (dessinée en
premier), de la valeur en degrés Celsius au centre et d'un message de confort en bas. Sur la
révision V1c, la carte chauffe et indique environ 4,7 °C de plus que l'air ambiant. L'écran est
effacé à l'arrêt (Ctrl-C dans la console).

Matériel : le capteur de température et l'écran de la carte, sur toutes les révisions. Aucun
montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Screen, Temperature

TEMP_MIN = 0
TEMP_MAX = 50
SEUIL_FROID = 16
SEUIL_FRAIS = 20
SEUIL_CONFORT = 26
SEUIL_CHAUD = 30
PAUSE_MS = 500

ecran = Screen()
ecran.begin()
capteur = Temperature()
capteur.begin()


def confort(temperature):
    if temperature < SEUIL_FROID:
        return 'Trop froid !'
    if temperature < SEUIL_FRAIS:
        return 'Un peu frais'
    if temperature <= SEUIL_CONFORT:
        return 'Confortable'
    if temperature <= SEUIL_CHAUD:
        return 'Un peu chaud'
    return 'Trop chaud !'


try:
    while True:
        temperature = capteur.read()

        ecran.clear()
        # La jauge est dessinée avant la valeur pour rester à l'arrière-plan.
        ecran.gauge(temperature, TEMP_MIN, TEMP_MAX)
        ecran.value(round(temperature, 1), unit='°C', label='Température')
        ecran.subtitle(confort(temperature))
        ecran.show()

        sleep_ms(PAUSE_MS)
finally:
    ecran.clear()
    ecran.show()
