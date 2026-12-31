"""Communication : bus SPI externe.

Vérifie le bus SPI externe (SPI2) sans module : envoie le texte `STeaMi` et affiche le texte
envoyé et le texte reçu, puis se termine. Le programme gère lui-même la broche de sélection (CS),
P16, mise à l'état bas pendant l'échange.

Matériel : un fil entre P14 (MISO) et P15 (MOSI) du connecteur edge ; chaque octet envoyé revient
alors sur MISO. Sans le fil, les octets reçus n'ont pas de sens. Pour un vrai module, régler
`baudrate`, `polarity` et `phase` d'après sa fiche technique, et le relier à P13 (SCK), P14, P15,
P16 (CS), au 3V3 et à la masse. Même montage sur toutes les révisions.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from machine import SPI, Pin

cs = Pin('P16', Pin.OUT, value=1)  # CS, active à l'état bas
spi = SPI(2, baudrate=1_000_000, polarity=0, phase=0)  # ou SPI("SPIEXT")

sent = b'STeaMi'
received = bytearray(len(sent))
cs.off()
spi.write_readinto(sent, received)  # envoie et reçoit en même temps
cs.on()

print('Envoyé :', sent)
print('Reçu   :', bytes(received))  # le même texte si P14 est relié à P15
