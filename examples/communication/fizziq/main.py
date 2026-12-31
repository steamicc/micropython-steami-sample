"""Communication : envoyer les mesures de la carte à FizziQ (essai).

La température (°C) part chaque seconde, et la distance (mm) cinq fois par seconde :

- par USB vers FizziQ Web (https://fizziqweb.web.app, Chrome ou Edge) : une ligne de texte par
  mesure, `FZ<canal>:<code>:<valeur>:<temps en ms>`, à 115200 bauds ;
- par Bluetooth vers l'application FizziQ : la carte s'annonce sous le nom `FizziQ Arduino -STEAMI`.

Protocole publié par FizziQ : https://github.com/Chris-FizziQ/FizziQ-Arduino (licence MIT). Ses
notifications partent sur la caractéristique 6E400002, et non 6E400003 comme dans le service UART
de Nordic.

Matériel : la carte seule, avec sa pile radio pour le Bluetooth.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Pour FizziQ Web, copier le programme sur la carte (`mpremote cp main.py :`), quitter
mpremote (un seul programme à la fois peut ouvrir le port série), puis redémarrer la carte.
"""

import asyncio
import struct
from time import ticks_ms

import aioble
import bluetooth
from steami import Distance, Temperature

NOM = 'FizziQ Arduino -STEAMI'  # l'application cherche ce début de nom ; jamais « radio » dedans

# Grandeur : numéro (Bluetooth), code et nombre de décimales (USB)
TEMPERATURE = (1, 'Tem', 1)  # °C
DISTANCE = (5, 'Dis', 0)  # mm

SERVICE_UUID = bluetooth.UUID('6E400001-B5A3-F393-E0A9-E50E24DCCA9E')
MESURES_UUID = bluetooth.UUID('6E400002-B5A3-F393-E0A9-E50E24DCCA9E')
COMMANDES_UUID = bluetooth.UUID('6E400003-B5A3-F393-E0A9-E50E24DCCA9E')

service = aioble.Service(SERVICE_UUID)
mesures = aioble.Characteristic(service, MESURES_UUID, notify=True)
# FizziQ écrit ici des commandes : elles sont acceptées, puis ignorées.
aioble.Characteristic(service, COMMANDES_UUID, write=True, write_no_response=True)
aioble.register_services(service)

connexion = None


def ligne_usb(grandeur, valeur, canal, temps):
    _, code, decimales = grandeur
    return f'FZ{canal}:{code}:{valeur:.{decimales}f}:{temps}'


def trame_ble(grandeur, valeur, canal, temps):
    """11 octets : `&`, canal, grandeur, valeur (float32) et temps (uint32), petit-boutistes."""
    return struct.pack('<BBBfI', ord('&'), canal, grandeur[0], valeur, temps)


def envoyer(grandeur, valeur, canal=0):
    temps = ticks_ms() % 1_000_000_000
    print(ligne_usb(grandeur, valeur, canal, temps))
    if connexion and connexion.is_connected():
        try:
            mesures.notify(connexion, trame_ble(grandeur, valeur, canal, temps))
        except OSError:
            pass  # file d'envoi pleine ou déconnexion : cette mesure est perdue


async def mesurer_temperature():
    thermometre = Temperature()
    while True:
        t = thermometre.read()
        if t == t:  # nan (différent de lui-même) si le capteur ne répond pas
            envoyer(TEMPERATURE, t)
        await asyncio.sleep_ms(1000)


async def mesurer_distance():
    telemetre = Distance()
    while True:
        mm = telemetre.read()
        if mm >= 0:  # -1 : aucun objet en vue
            envoyer(DISTANCE, mm)
        await asyncio.sleep_ms(200)


async def annoncer():
    global connexion
    while True:
        # Le nom et le service dépassent 31 octets : aioble met le nom dans la réponse de scan.
        connexion = await aioble.advertise(100_000, name=NOM, services=[SERVICE_UUID])
        print('Connexion de', connexion.device)
        await connexion.disconnected(timeout_ms=None)
        connexion = None
        print('Déconnexion')


async def main():
    await asyncio.gather(mesurer_temperature(), mesurer_distance(), annoncer())


asyncio.run(main())
