"""Communication : voisins Bluetooth.

Écoute les annonces Bluetooth pendant 5 secondes, puis affiche chaque appareil trouvé, du plus
proche au plus lointain d'après la force du signal (RSSI, en dBm), avec son adresse et son nom
(`?` quand il n'en annonce pas), puis le nombre d'appareils trouvés. Le programme se termine
ensuite.

Matériel : aucun montage ; la pile radio BLE HCI Layer doit être installée sur la carte, sinon
l'activation du Bluetooth échoue. Même programme sur toutes les révisions.

Un RSSI proche de -40 dBm signale un appareil tout près ; vers -90 dBm, il est loin ou derrière un
obstacle.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

import asyncio

import aioble


async def scan(duration_ms=5000):
    found = {}  # adresse -> (nom, RSSI)
    # active=True demande aussi la réponse de scan, qui contient souvent le nom
    async with aioble.scan(
        duration_ms, interval_us=30000, window_us=30000, active=True
    ) as scanner:
        async for result in scanner:
            name = result.name() or found.get(result.device.addr_hex(), ('?',))[0]
            found[result.device.addr_hex()] = (name, result.rssi)

    # Du signal le plus fort au plus faible
    for address, (name, rssi) in sorted(found.items(), key=lambda e: -e[1][1]):
        print(address, rssi, 'dBm', name)
    print(len(found), 'appareils trouvés')


asyncio.run(scan())
