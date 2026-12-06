from pins import *  # pour BATTERY.current() et SCREEN si dispo

import bluetooth
import aioble
import uasyncio as asyncio
import urandom
import struct

# ==========================
# CONFIGURATION
# ==========================
N_MEASURES = 10  # nombre de mesures par scénario
ADV_MS = 10_000  # durée des annonces : couvre la fenêtre de mesure (~6 s)


# --- Fonction de mesure ---
# Asynchrone : les annonces BLE tournent dans une tâche pendant les mesures.
async def measure_average(n=N_MEASURES, action_before=None, action_after=None):
    values = []
    if action_before:
        action_before()
        await asyncio.sleep(1)  # stabilisation

    for _ in range(n):
        val = -BATTERY.current()  # négatif en décharge : consommation positive
        values.append(val)
        await asyncio.sleep(0.5)

    if action_after:
        action_after()

    return sum(values) / len(values) if values else 0


adv_task = None


async def advertise(label, interval_us):
    print(f">> Advertising {label} ({interval_us // 1000} ms interval)")
    adv_payload = aioble.advertising_payload(
        name=f"STM32WB55_{label}", manufacturer_data=struct.pack("h", urandom.getrandbits(8))
    )
    try:
        await aioble.advertise(
            interval_us=interval_us, adv_data=adv_payload, connectable=False, timeout_ms=ADV_MS
        )
    except asyncio.TimeoutError:
        pass


def start_adv_fast():
    global adv_task
    adv_task = asyncio.create_task(advertise("FAST", 100_000))  # 100 ms


def start_adv_slow():
    global adv_task
    adv_task = asyncio.create_task(advertise("SLOW", 1_000_000))  # 1 seconde


def stop_adv():
    # Arrête les annonces : chaque mesure commence sans l'annonce précédente
    if adv_task:
        adv_task.cancel()


# --- Ligne de résultat pour l'affichage sur OLED ---
def result_line(title, val):
    return f"{title}: {val:.1f} mA"


async def main():
    while True:
        # ==========================
        # TEST 1 : Consommation témoin
        # ==========================
        def baseline_action():
            print(">> TEMOIN (repos)")

        curr_baseline = await measure_average(action_before=baseline_action)
        print(f"[TEMOIN] Consommation : {curr_baseline:.2f} mA")

        # ==========================
        # TEST 2 : Advertising rapide
        # ==========================
        ble = bluetooth.BLE()
        ble.active(True)

        curr_adv_fast = await measure_average(action_before=start_adv_fast, action_after=stop_adv)
        print(
            f"[ADV RAPIDE] Consommation : {curr_adv_fast:.2f} mA soit {curr_adv_fast - curr_baseline:.2f} mA d'ecart du temoin"
        )

        # ==========================
        # TEST 3 : Advertising lent
        # ==========================
        curr_adv_slow = await measure_average(action_before=start_adv_slow, action_after=stop_adv)
        print(
            f"[ADV LENT] Consommation : {curr_adv_slow:.2f} mA soit {curr_adv_slow - curr_baseline:.2f} mA d'ecart du temoin"
        )

        # ==========================
        # Résumé affichage OLED
        # ==========================
        SCREEN.clear()

        show_lines(
            [
                result_line("T", curr_baseline),
                result_line("ADV R", curr_adv_fast),
                result_line("ADV L", curr_adv_slow),
            ]
        )

        SCREEN.show()

        # Pause avant nouvelle série de mesures
        await asyncio.sleep(5)
        SCREEN.clear()
        SCREEN.show()
        ble.active(False)


asyncio.run(main())
