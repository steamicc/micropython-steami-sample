from pins import *  # begin() de l'écran avant les imports BLE : il alloue 40 Ko
from micropython import const
import asyncio
import aioble
import bluetooth
import struct
import time

# UUIDs
_ENV_SENSE_UUID = bluetooth.UUID(0x181A)
_ENV_SENSE_TEMP_UUID = bluetooth.UUID(0x2A6E)
_DEVICE_NAME_UUID = bluetooth.UUID("12345678-1234-5678-1234-56789abcdef0")
_ADV_APPEARANCE_GENERIC_THERMOMETER = const(768)
_ADV_INTERVAL_MS = 250_000

# BLE setup
ble = bluetooth.BLE()
ble.active(True)
mac_bytes = ble.config('mac')[1]
mac_suffix = ''.join(f'{b:02X}' for b in mac_bytes[-2:])
device_name = f"STeaMi-{mac_suffix}"
print("Device name:", device_name)

# Global variables
distance = 0
connected_devices = []
devices_index = 0
client_name = "unknown"

# BLE service and characteristics
temp_service = aioble.Service(_ENV_SENSE_UUID)
temp_characteristic = aioble.Characteristic(
    temp_service, _ENV_SENSE_TEMP_UUID, read=True, notify=True
)
device_name_char = aioble.Characteristic(
    temp_service, _DEVICE_NAME_UUID, write=True, capture=True
)
aioble.register_services(temp_service)

# Mesure de la consommation moyenne
async def measure_average(duration_s=1, label=""):
    values = []
    start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), start) < duration_s * 1000:
        val = -BATTERY.current()  # négatif en décharge : consommation positive
        values.append(val)
        await asyncio.sleep(0.25)
    avg = sum(values) / len(values) if values else 0
    print(f"[{label}] Moyenne {avg:.2f} mA")
    return avg

# Encode distance as little-endian signed short
def _encode_distance(distance_mm):
    return struct.pack("<h", int(distance_mm))

# Task to read distance and update characteristic
async def sensor_task():
    global distance
    while True:
        distance = DISTANCE.read()
        temp_characteristic.write(_encode_distance(distance), send_update=True)
        await asyncio.sleep_ms(1000)

# Task to handle BLE peripheral functionality
async def peripheral_task():
    global client_name
    while True:
        asyncio.create_task(measure_average(0.25,"Advertise"))
        async with await aioble.advertise(
            _ADV_INTERVAL_MS,
            name=device_name,
            services=[_ENV_SENSE_UUID],
            appearance=_ADV_APPEARANCE_GENERIC_THERMOMETER,
        ) as connection:
            print("Connection from", connection.device)

            # Wait for client to write its name
            registered_name = None
            try:

                asyncio.create_task(measure_average(1,"Connexion"))
                con,data = await device_name_char.written(timeout_ms=5000)
                client_name = data.decode()
                connected_devices.append(client_name)
                registered_name = client_name
                print("Client name received:", client_name)
            except asyncio.TimeoutError:
                print("No client name received.")

            await connection.disconnected(timeout_ms=None)
            if registered_name in connected_devices:
                connected_devices.remove(registered_name)

# Task to handle display
async def display_task():
    global devices_index, connected_devices, device_name, distance, client_name
    while True:
        SCREEN.clear()
        SCREEN.title(device_name)
        display_menu(connected_devices, devices_index)
        SCREEN.text(f"{distance}mm", "S")
        SCREEN.show()
        await asyncio.sleep(0.1)

# Task to handle button inputs
async def button_task():
    global devices_index, connected_devices
    while True:
        button = await wait_for_button()
        if button == "A" and connected_devices:
            devices_index = (devices_index + 1) % len(connected_devices)
        elif button == "B" and connected_devices:
            devices_index = (devices_index - 1) % len(connected_devices)
        elif button == "MENU":
            # Handle menu action here
            pass
        await asyncio.sleep(0.1)

# Main function to run all tasks
async def main():
    await asyncio.gather(
        sensor_task(),
        peripheral_task(),
        display_task(),
        button_task()
    )

asyncio.run(main())
