"""Communication : thermomètre Bluetooth.

Annonce le nom `STeaMi-temp` et le service standard Environmental Sensing (0x181A), dont la
caractéristique Temperature (0x2A6E) contient la température en centièmes de degré, mise à jour
chaque seconde et affichée sur la console série (`mpremote`). Sans fin (Ctrl-C pour arrêter). Une
application de test Bluetooth (nRF Connect, LightBlue) s'y connecte, lit la valeur ou s'y abonne.
Un seul appareil connecté à la fois : l'annonce reprend après la déconnexion.

Matériel : aucun montage ; la pile radio BLE HCI Layer doit être installée sur la carte.

Selon la révision : `steami.Temperature` choisit le capteur, le BME280 sur une V1c, le WSEN-HIDS ou
le WSEN-PADS sur une V1a ou une V1b. Le même programme tourne sur les trois révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

import asyncio
import struct

import aioble
import bluetooth
from steami import Temperature

# Service et caractéristique définis par le Bluetooth SIG
ENV_SENSE_UUID = bluetooth.UUID(0x181A)  # Environmental Sensing
TEMPERATURE_UUID = bluetooth.UUID(0x2A6E)  # Temperature

service = aioble.Service(ENV_SENSE_UUID)
characteristic = aioble.Characteristic(service, TEMPERATURE_UUID, read=True, notify=True)
aioble.register_services(service)

temperature = Temperature()


async def measure():
    while True:
        t = temperature.read()
        if t == t:  # nan (différent de lui-même) si le capteur ne répond pas
            # Entier signé de 16 bits, en centièmes de degré
            characteristic.write(struct.pack('<h', int(t * 100)), send_update=True)
            print('Température :', round(t, 2), '°C')
        await asyncio.sleep_ms(1000)


async def advertise():
    while True:
        # Annonce toutes les 250 ms, jusqu'à la connexion d'un appareil
        async with await aioble.advertise(
            250_000, name='STeaMi-temp', services=[ENV_SENSE_UUID]
        ) as connection:
            print('Connexion de', connection.device)
            await connection.disconnected(timeout_ms=None)
            print('Déconnexion')


async def main():
    await asyncio.gather(asyncio.create_task(measure()), asyncio.create_task(advertise()))


asyncio.run(main())
