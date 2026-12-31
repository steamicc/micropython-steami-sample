"""Communication : bus I2C interne.

Affiche la révision de la carte (`Steami.release_name()`), puis la liste des adresses qui répondent
sur le bus interne (I2C1), puis se termine. L'expandeur des boutons (0x20) est d'abord sorti de son
reset, sinon il ne répond pas.

Matériel : les composants de la carte, aucun montage. Le bus interne est unique : le programme
utilise `Steami.i2c()` et ne crée pas un second `I2C` sur les mêmes broches.

Selon la révision : sur une V1a ou une V1b, WSEN-HIDS (0x5f), WSEN-PADS (0x5d) et APDS-9960 (0x39)
répondent, et le pont DAPLink (0x3b) peut ne pas répondre sur la V1a ; sur une V1c, le BME280
(0x76) remplace ces trois-là, et l'APDS-9960 est absent. Communs : LIS2MDL (0x1e), MCP23009E
(0x20), VL53L1X (0x29), pont DAPLink (0x3b), BQ27441 (0x55, batterie branchée) et ISM330DL (0x6b).

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from machine import Pin
from steami import Steami

# L'expandeur MCP23009E (0x20) ne répond qu'une fois sorti de son reset
Pin('RST_EXPANDER', Pin.OUT).on()
sleep_ms(10)

print('Carte :', Steami.release_name())  # V1c, ou V1a/V1b
i2c = Steami.i2c()  # le bus I2C1, partagé avec les classes steami
print('Adresses :', [hex(address) for address in i2c.scan()])
