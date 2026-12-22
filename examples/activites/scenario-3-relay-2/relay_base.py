"""Nœud relais du scénario 3.

Module commun : la version de référence est dans `modules/`, chaque exemple en garde une
copie (voir `modules/README.md`).

Un relais écoute tous les nœuds et réannonce sous son propre nom chaque nouveau message,
avec un relais de plus (hop). Ensemble, les relais forment un maillage : un message de P1
arrive à P2 même quand P2 est hors de portée de P1.
"""

import asyncio
import random

import aioble
from mesh import MAX_HOPS, NODES, decode, encode, is_new

SCAN_MS = 800  # Écouter 800 ms (et un peu plus, voir JITTER_BITS)...
ADV_MS = 300  # ...puis réannoncer chaque nouveau message 300 ms
# Chaque écoute dure de 0 à 127 ms de plus, au hasard : sans cela, des cartes de même
# cycle peuvent rester calées ensemble et ne plus s'entendre
JITTER_BITS = 7


async def ble_task(device_name):
    print(f'Relais {device_name} actif')
    last_seq = {}

    while True:
        # === Collecter les nouveaux messages ===
        to_forward = []
        async with aioble.scan(
            SCAN_MS + random.getrandbits(JITTER_BITS),
            interval_us=30000,
            window_us=30000,
            active=True,
        ) as scanner:
            async for result in scanner:
                name = result.name()
                if not name or name == device_name or name not in NODES:
                    continue
                message = decode(result.adv_data)
                if not message:
                    continue
                src, dst, seq, hop, value = message
                if src == device_name or hop >= MAX_HOPS or not is_new(last_seq, src, seq):
                    continue
                to_forward.append(message)

        # === Les réannoncer, avec un relais de plus ===
        for src, dst, seq, hop, value in to_forward:
            print(f'{device_name} relaie {value} mm de {src} à {dst} (saut {hop + 1})')
            try:
                await aioble.advertise(
                    interval_us=100_000,
                    adv_data=encode(device_name, src, dst, seq, hop + 1, value),
                    connectable=False,
                    timeout_ms=ADV_MS,
                )
            except asyncio.TimeoutError:
                pass  # Fin normale d'une annonce non connectable


async def display_task(screen, name):
    while True:
        screen.clear()
        screen.text(name, 'N')
        # 13 caractères : sur la ligne du milieu, là où le cercle est le plus large
        label = 'Relais maillé'
        y = (screen.height - screen.text_height()) // 2
        screen.text(label, ((screen.width - len(label) * 8) // 2, y))
        screen.show()
        await asyncio.sleep(0.5)


async def run(device_name, screen):
    """Lance le relais : screen = Screen de la carte."""
    await asyncio.gather(ble_task(device_name), display_task(screen, device_name))
