"""Communication : liaison avec un téléphone.

Le programme de la page Blocs du wiki (Bluetooth, « Liaison avec un téléphone »). Un
téléphone ou un ordinateur se connecte à la carte en Bluetooth, comme sur une liaison série
(service UART de Nordic), et reçoit chaque seconde la température de la carte, en °C, suivie
d'un retour à la ligne. Au démarrage, la console écrit l'adresse de la carte, qui s'annonce
sous le nom `WB55-UART`.

Matériel : la carte seule, avec sa pile radio (voir la page Bluetooth du wiki). Côté
téléphone, une application de terminal Bluetooth qui sait se connecter à un service UART
Nordic (« Serial Bluetooth Terminal », « nRF Toolbox »…). Même programme sur toutes les
révisions.

Le module `stm32_ble_uart.py` (à copier à côté de ce fichier) a la même interface que celui
que l'éditeur Vittascience envoie sur la carte avec les blocs Bluetooth.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

import utime
import bluetooth
from stm32_ble_uart import UART_BLE
from steami import Temperature

ble = bluetooth.BLE()
uart = UART_BLE(ble)
steami_temperature = Temperature()

while True:
    utime.sleep_ms(1000)
    uart.write(str(steami_temperature.read()) + '\n')
