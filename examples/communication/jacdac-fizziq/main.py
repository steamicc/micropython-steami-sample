"""Communication : envoyer à FizziQ les mesures des modules Jacdac (essai).

Avec le Climate Action Kit de Forward Education, envoie cinq fois par seconde la distance, et chaque
seconde les autres mesures, par USB vers FizziQ Web et par Bluetooth vers l'application FizziQ :

- Sonar Sensor : la distance, en mm ;
- Moisture Sensor : l'humidité du sol, de 0 à 100 (« analogique », canal 0) ;
- Solar Sensor : la lumière, de 0 à 100 (« analogique », canal 1) ;
- Dial Button : la position, en crans (« analogique », canal 2).

FizziQ n'a pas de grandeur publiée pour ces trois dernières mesures. Son « humidité » est celle de
l'air et sa « lumière » est en lux : les utiliser donnerait un nom ou une unité faux. Un module absent
n'envoie rien, et la console affiche une ligne J01.

Matériel : un ou plusieurs de ces modules sur le connecteur Jacdac de la carte, sans le Breakout
Board ; la pile radio pour le Bluetooth.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Copier `main.py` et `fizziq.py` sur la carte (`mpremote cp main.py fizziq.py :`), quitter mpremote
pour libérer le port série, puis redémarrer la carte.
"""

import asyncio

from fizziq import ANALOGIQUE, DISTANCE, FizziQ
from jacdac import MoistureSensor, RotaryButton, SolarSensor, SonarSensor

DISTANCE_MAX_CM = 400  # au-delà, le sonar n'a pas reçu d'écho : il a déjà donné 8 ou 16 m

fizziq = FizziQ('STEAMI')
sonar = SonarSensor()
sonde = MoistureSensor()
soleil = SolarSensor()
molette = RotaryButton()


async def mesurer_distance():
    lectures = []
    while True:
        cm = sonar.distance()
        if cm <= DISTANCE_MAX_CM:  # faux aussi pour nan
            lectures.append(cm)
            if len(lectures) > 3:
                lectures.pop(0)
            # Le sonar saute d'une lecture à l'autre : garder celle du milieu.
            if len(lectures) == 3:
                fizziq.envoyer(DISTANCE, sorted(lectures)[1] * 10)
        await asyncio.sleep_ms(200)


async def mesurer_reste():
    while True:
        fizziq.envoyer(ANALOGIQUE, sonde.moisture(), 0)
        fizziq.envoyer(ANALOGIQUE, soleil.light_level(), 1)
        fizziq.envoyer(ANALOGIQUE, molette.position(), 2)
        await asyncio.sleep_ms(1000)


async def main():
    await asyncio.gather(mesurer_distance(), mesurer_reste(), fizziq.annoncer())


asyncio.run(main())
