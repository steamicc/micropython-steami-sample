"""
Liaison série Bluetooth (Nordic UART Service, NUS) pour la carte STeaMi : un téléphone ou un
ordinateur se connecte à la carte et échange des textes avec elle.

Même interface que le module `stm32_ble_uart` que l'éditeur Vittascience envoie sur la carte
avec les blocs « [Bluetooth] envoyer des données » et « [Bluetooth] si message reçu » : un
programme en blocs tourne aussi avec mpremote, avec cette copie à côté de son `main.py`. Comme
celui de l'éditeur, il annonce le nom `WB55-UART` et écrit l'adresse de la carte au démarrage.

D'après les exemples `ble_uart_peripheral.py` et `ble_advertising.py` de MicroPython
(https://github.com/micropython/micropython/tree/master/examples/bluetooth),
Copyright (c) 2013-2019 Damien P. George, sous licence MIT.

Module commun : la version de référence est dans `modules/`, chaque exemple en garde une
copie (voir `modules/README.md`).

Utilisation :
    import bluetooth
    from stm32_ble_uart import UART_BLE
    uart = UART_BLE(bluetooth.BLE())  # annonce la carte et écrit son adresse
    uart.write('bonjour\\n')          # vers chaque appareil connecté (notification)
    if uart.any():                    # texte reçu d'un appareil connecté
        texte = uart.read().decode()
"""

import struct
from binascii import hexlify

import bluetooth
from micropython import const

_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)

_FLAG_WRITE = const(0x0008)
_FLAG_NOTIFY = const(0x0010)

# Le service UART de Nordic : la carte notifie TX, l'appareil connecté écrit dans RX.
_UART_UUID = bluetooth.UUID('6E400001-B5A3-F393-E0A9-E50E24DCCA9E')
_UART_TX = (bluetooth.UUID('6E400003-B5A3-F393-E0A9-E50E24DCCA9E'), _FLAG_NOTIFY)
_UART_RX = (bluetooth.UUID('6E400002-B5A3-F393-E0A9-E50E24DCCA9E'), _FLAG_WRITE)
_UART_SERVICE = (_UART_UUID, (_UART_TX, _UART_RX))

_ADV_TYPE_FLAGS = const(0x01)
_ADV_TYPE_NAME = const(0x09)
_ADV_TYPE_APPEARANCE = const(0x19)
_ADV_APPEARANCE_GENERIC_COMPUTER = const(128)


def _annonce(nom):
    """Trame d'annonce : drapeaux, nom complet et apparence (31 octets au plus)."""
    trame = bytearray()

    def ajouter(type_, valeur):
        trame.extend(struct.pack('BB', len(valeur) + 1, type_) + valeur)

    ajouter(_ADV_TYPE_FLAGS, struct.pack('B', 0x06))  # visible, pas de Bluetooth classique
    ajouter(_ADV_TYPE_NAME, nom.encode())
    ajouter(_ADV_TYPE_APPEARANCE, struct.pack('<h', _ADV_APPEARANCE_GENERIC_COMPUTER))
    return trame


class UART_BLE:
    """Périphérique UART Bluetooth : annonce, accepte les connexions, envoie et reçoit."""

    def __init__(self, ble, name='WB55-UART', rxbuf=100):
        self._ble = ble
        self._ble.active(True)
        self._ble.irq(self._irq)
        ((self._tx_handle, self._rx_handle),) = self._ble.gatts_register_services((_UART_SERVICE,))
        # Une écriture plus longue que la caractéristique ajoute au tampon au lieu d'écraser.
        self._ble.gatts_set_buffer(self._rx_handle, rxbuf, True)
        self._connexions = set()
        self._recu = bytearray()
        self._handler = None
        self._trame = _annonce(name)
        print('Adresse MAC : %s' % hexlify(self._ble.config('mac')[1]).decode())
        self._advertise()

    def irq(self, handler):
        """Appelle handler() à chaque texte reçu."""
        self._handler = handler

    def _irq(self, event, data):
        if event == _IRQ_CENTRAL_CONNECT:
            conn_handle, _, _ = data
            self._connexions.add(conn_handle)
        elif event == _IRQ_CENTRAL_DISCONNECT:
            conn_handle, _, _ = data
            self._connexions.discard(conn_handle)
            self._advertise()  # de nouveau visible pour une autre connexion
        elif event == _IRQ_GATTS_WRITE:
            conn_handle, value_handle = data
            if conn_handle in self._connexions and value_handle == self._rx_handle:
                self._recu += self._ble.gatts_read(self._rx_handle)
                if self._handler:
                    self._handler()

    def any(self):
        """Nombre d'octets reçus pas encore lus."""
        return len(self._recu)

    def read(self, sz=None):
        """Les sz premiers octets reçus (tous par défaut), retirés du tampon."""
        if not sz:
            sz = len(self._recu)
        resultat = self._recu[0:sz]
        self._recu = self._recu[sz:]
        return resultat

    def write(self, data):
        """Envoie data (texte ou octets) à chaque appareil connecté. Sans connexion, rien."""
        for conn_handle in self._connexions:
            self._ble.gatts_notify(conn_handle, self._tx_handle, data)

    def close(self):
        """Coupe les connexions."""
        for conn_handle in self._connexions:
            self._ble.gap_disconnect(conn_handle)
        self._connexions.clear()

    def _advertise(self, interval_us=500000):
        self._ble.gap_advertise(interval_us, adv_data=self._trame)
