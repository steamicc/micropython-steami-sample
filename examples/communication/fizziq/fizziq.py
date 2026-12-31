"""Envoi de mesures à FizziQ, par USB et par Bluetooth.

Protocole publié par FizziQ : https://github.com/Chris-FizziQ/FizziQ-Arduino (licence MIT).

Utilisation :
    fizziq = FizziQ('STEAMI')             # nom Bluetooth : FizziQ Arduino -STEAMI
    asyncio.create_task(fizziq.annoncer())
    fizziq.envoyer(DISTANCE, 250)         # en mm, affiché « Distance »
    fizziq.envoyer(DISTANCE, 400, 1)      # canal 1, affiché « Distance (1) »

FizziQ Web lit toute ligne qui contient « : » comme une mesure : le programme ne doit rien écrire
d'autre avec ce signe dans la console.
"""

import struct
from time import ticks_ms

import aioble
import bluetooth

CANAUX = 6  # de 0 à 5

# Grandeur : numéro (Bluetooth), code et nombre de décimales (USB), nom affiché par FizziQ Web
# (« Accélération absolue » est abrégé, pour tenir sur l'écran de la carte)
TEMPERATURE = (1, 'Tem', 1, 'Température')  # °C
PRESSION = (2, 'Pre', 1, 'Pression atm')  # hPa
HUMIDITE = (4, 'Hum', 1, 'Humidité')  # %
DISTANCE = (5, 'Dis', 0, 'Distance')  # mm
ECLAIREMENT = (6, 'Lum', 0, 'Éclairement')  # lux
ACCELERATION = (18, 'Acc', 1, 'Accélération')  # m/s²
ANALOGIQUE = (31, 'an', 1, 'Analogique')  # sans unité

_SERVICE_UUID = bluetooth.UUID('6E400001-B5A3-F393-E0A9-E50E24DCCA9E')
# Les mesures partent sur 6E400002, et non 6E400003 comme dans le service UART de Nordic.
_MESURES_UUID = bluetooth.UUID('6E400002-B5A3-F393-E0A9-E50E24DCCA9E')
_COMMANDES_UUID = bluetooth.UUID('6E400003-B5A3-F393-E0A9-E50E24DCCA9E')


def nom_affiche(grandeur, canal):
    """Le nom que montre FizziQ : « Distance », puis « Distance (1) » à « Distance (5) »."""
    return f'{grandeur[3]} ({canal})' if canal else grandeur[3]


def ligne_usb(grandeur, valeur, canal, temps):
    return f'FZ{canal}:{grandeur[1]}:{valeur:.{grandeur[2]}f}:{temps}'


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

    def est_connecte(self):
        """Vrai si un appareil est relié par Bluetooth."""
        return self._connexion is not None and self._connexion.is_connected()

    def envoyer(self, grandeur, valeur, canal=0):
        temps = ticks_ms() % 1_000_000_000
        print(ligne_usb(grandeur, valeur, canal, temps))
        if self.est_connecte():
            try:
                self._mesures.notify(self._connexion, trame_ble(grandeur, valeur, canal, temps))
            except OSError:
                pass  # file d'envoi pleine ou déconnexion : cette mesure est perdue

    async def annoncer(self):
        """Tâche sans fin : rend la carte visible, et de nouveau après chaque déconnexion."""
        while True:
            # Le nom et le service dépassent 31 octets : aioble met le nom dans la réponse de scan.
            self._connexion = await aioble.advertise(
                100_000, name=self._nom, services=[_SERVICE_UUID]
            )
            await self._connexion.disconnected(timeout_ms=None)
            self._connexion = None
