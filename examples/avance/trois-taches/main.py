"""Avancé : trois tâches avec asyncio.

Pendant 30 secondes, trois tâches `asyncio` tournent ensemble : l'une fait clignoter la LED bleue
(100 ms allumée, 900 ms éteinte), une autre affiche la température sur l'écran toutes les deux
secondes, la troisième compte les appuis sur le bouton A (un `ThreadSafeFlag` levé par une
interruption) et les affiche sur la console. Le programme se termine ensuite, LED éteinte.

Matériel : l'écran, la LED bleue, le bouton A et le capteur de température de la carte, aucun
montage. Le même programme tourne sur V1a, V1b et V1c : `steami.Screen` et `steami.Temperature`
choisissent la puce de la révision (SSD1327 ou GC9A01 ; WSEN-HIDS ou BME280).

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

import asyncio

from machine import Pin
from steami import Screen, Temperature

screen = Screen()
screen.begin()
temperature = Temperature()
led = Pin('LED_BLUE', Pin.OUT)
bouton_a = Pin('A_BUTTON', Pin.IN, Pin.PULL_UP)

# Un ThreadSafeFlag peut être levé depuis une interruption.
appui = asyncio.ThreadSafeFlag()
bouton_a.irq(lambda pin: appui.set(), Pin.IRQ_FALLING, hard=True)


async def clignoter():
    while True:
        led.on()
        await asyncio.sleep_ms(100)
        led.off()
        await asyncio.sleep_ms(900)


async def afficher():
    while True:
        screen.clear()
        screen.title('asyncio')
        screen.value(temperature.read(), label='Temp', unit='C')
        screen.show()
        await asyncio.sleep(2)


async def compter():
    appuis = 0
    while True:
        await appui.wait()
        appuis += 1
        print('Appuis sur A :', appuis)


async def main():
    asyncio.create_task(clignoter())
    asyncio.create_task(afficher())
    asyncio.create_task(compter())
    await asyncio.sleep(30)  # fin du programme après 30 s


try:
    asyncio.run(main())
finally:
    bouton_a.irq(None)
    led.off()
    asyncio.new_event_loop()  # efface les tâches restantes
