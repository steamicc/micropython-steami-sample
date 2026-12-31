"""Envoi de mesures à FizziQ, par USB et par Bluetooth (essai).

Protocole publié par FizziQ : https://github.com/Chris-FizziQ/FizziQ-Arduino (licence MIT).

Utilisation :
    fizziq = FizziQ('STEAMI')             # nom Bluetooth : FizziQ Arduino -STEAMI
    asyncio.create_task(fizziq.annoncer())
    fizziq.envoyer(DISTANCE, 250)         # en mm, sur le canal 0
    fizziq.envoyer(ANALOGIQUE, 42, 1)     # sur le canal 1
"""

import struct
from time import ticks_ms

import aioble
import bluetooth

# Grandeur : numéro (Bluetooth), code et nombre de décimales (USB)
TEMPERATURE = (1, 'Tem', 1)  # °C
HUMIDITE = (4, 'Hum', 1)  # humidité relative de l'air, en %
DISTANCE = (5, 'Dis', 0)  # mm
ANALOGIQUE = (31, 'an', 1)  # sans unité

_SERVICE_UUID = bluetooth.UUID('6E400001-B5A3-F393-E0A9-E50E24DCCA9E')
_MESURES_UUID = bluetooth.UUID('6E400002-B5A3-F393-E0A9-E50E24DCCA9E')
_COMMANDES_UUID = bluetooth.UUID('6E400003-B5A3-F393-E0A9-E50E24DCCA9E')


def ligne_usb(grandeur, valeur, canal, temps):
    _, code, decimales = grandeur
    return f'FZ{canal}:{code}:{valeur:.{decimales}f}:{temps}'


def trame_ble(grandeur, valeur, canal, temps):
    """11 octets : `&`, canal, grandeur, valeur (float32) et temps (uint32), petit-boutistes."""
    return struct.pack('<BBBfI', ord('&'), canal, grandeur[0], valeur, temps)


class FizziQ:
    def __init__(self, nom='STEAMI'):
        self._nom = 'FizziQ Arduino -' + nom  # jamais « radio » dedans
        service = aioble.Service(_SERVICE_UUID)
        self._mesures = aioble.Characteristic(service, _MESURES_UUID, notify=True)
        # FizziQ écrit ici des commandes : elles sont acceptées, puis ignorées.
        aioble.Characteristic(service, _COMMANDES_UUID, write=True, write_no_response=True)
        aioble.register_services(service)
        self._connexion = None

    def envoyer(self, grandeur, valeur, canal=0):
        """Envoie une mesure ; nan (mesure absente) n'est pas envoyé."""
        if valeur != valeur:
            return
        temps = ticks_ms() % 1_000_000_000
        print(ligne_usb(grandeur, valeur, canal, temps))
        if self._connexion and self._connexion.is_connected():
            try:
                self._mesures.notify(self._connexion, trame_ble(grandeur, valeur, canal, temps))
            except OSError:
                pass  # file d'envoi pleine ou déconnexion : cette mesure est perdue

    async def annoncer(self):
        """Tâche sans fin : rend la carte visible, et de nouveau après chaque déconnexion."""
        while True:
            self._connexion = await aioble.advertise(
                100_000, name=self._nom, services=[_SERVICE_UUID]
            )
            print('Connexion de', self._connexion.device)
            await self._connexion.disconnected(timeout_ms=None)
            self._connexion = None
            print('Déconnexion')
