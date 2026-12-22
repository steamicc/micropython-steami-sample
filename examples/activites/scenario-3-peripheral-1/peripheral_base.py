"""Nœud périphérique du scénario 3.

Module commun : la version de référence est dans `modules/`, chaque exemple en garde une
copie (voir `modules/README.md`).

Un périphérique mesure une distance et l'envoie au périphérique suivant de la chaîne
(P1 -> P2 -> P3 -> P1), à travers les relais. Il écoute les relais pour les messages qui
lui sont destinés, et allume sa LED quand la distance reçue est sous THRESHOLD_MM.
"""

import asyncio
import random

import aioble
from mesh import NODES, decode, encode, is_new

THRESHOLD_MM = 300
ADV_MS = 500  # Annoncer chaque message 500 ms...
SCAN_MS = 1000  # ...puis écouter les relais 1 s (et un peu plus, voir JITTER_BITS)
# Chaque écoute dure de 0 à 127 ms de plus, au hasard : sans cela, des cartes de même
# cycle peuvent rester calées ensemble et ne plus s'entendre
JITTER_BITS = 7


def next_peripheral(name):
    """P1 envoie à P2, P2 à P3 et P3 à P1."""
    peripherals = [n for n in NODES if n.startswith('STeaMi-P')]
    return peripherals[(peripherals.index(name) + 1) % len(peripherals)]


async def ble_task(device_name, distance, leds, color):
    dst = next_peripheral(device_name)
    print(f'Périphérique {device_name} actif, envoie à {dst}')
    # Départ aléatoire : après un redémarrage, les relais ignoreraient un départ à 0
    # tant qu'il n'a pas rattrapé le dernier numéro qu'ils ont vu.
    seq = random.getrandbits(8)
    last_seq = {}

    while True:
        # === Envoyer la distance locale ===
        mm = distance.read()
        seq = (seq + 1) % 256
        try:
            await aioble.advertise(
                interval_us=100_000,
                adv_data=encode(device_name, device_name, dst, seq, 0, mm),
                connectable=False,
                timeout_ms=ADV_MS,
            )
        except asyncio.TimeoutError:
            pass  # Fin normale d'une annonce non connectable
        print(f'{device_name} a envoyé {mm} mm à {dst} (séq. {seq})')

        # === Recevoir les messages adressés à ce périphérique ===
        async with aioble.scan(
            SCAN_MS + random.getrandbits(JITTER_BITS),
            interval_us=30000,
            window_us=30000,
            active=True,
        ) as scanner:
            async for result in scanner:
                name = result.name()
                if not name or not name.startswith('STeaMi-R'):
                    continue
                message = decode(result.adv_data)
                if not message:
                    continue
                src, msg_dst, msg_seq, hop, value = message
                if msg_dst != device_name or not is_new(last_seq, src, msg_seq):
                    continue
                if 0 <= value < THRESHOLD_MM:  # -1 : rien à portée, donc loin
                    leds.on(color)
                else:
                    leds.off(color)
                print(f'{device_name} a reçu {value} mm de {src} via {name} ({hop} sauts)')


async def display_task(screen, name):
    while True:
        screen.clear()
        # Deux lignes centrées sur l'écran, séparées d'une hauteur de texte plus une marge
        label = 'Périphérique'
        step = screen.text_height() + screen.u(2)
        y = (screen.height - step - screen.text_height()) // 2
        screen.text(label, ((screen.width - len(label) * 8) // 2, y))
        screen.text(name, ((screen.width - len(name) * 8) // 2, y + step))
        screen.show()
        await asyncio.sleep(0.5)


async def run(device_name, screen, distance, leds, color):
    """Lance le périphérique : screen (Screen), distance (Distance), leds (Led), color (Led.RED...)."""
    await asyncio.gather(
        ble_task(device_name, distance, leds, color), display_task(screen, device_name)
    )
