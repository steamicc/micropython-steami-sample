"""Activité « Consommation d'une connexion BLE, côté périphérique ».

L'autre carte fait tourner battery-ble-talk-central.

La carte, nommée STeaMi- suivi des 2 derniers octets de son adresse, annonce toutes
les 250 ms un service Environmental Sensing (0x181A) avec deux caractéristiques :
  0x2A6E : la distance du capteur VL53L1X en mm, int16 petit-boutiste, mise à jour
           chaque seconde (lecture et notification) ;
  12345678-1234-5678-1234-56789abcdef0 : le central y écrit son nom.
L'écran montre le nom de la carte, le client connecté (ou « Aucun appareil ») et la
distance. La console série donne le courant moyen de la batterie pendant l'annonce
(0,25 s) et pendant l'attente du nom du client (1 s), une mesure toutes les 0,25 s.

Matériel : jauge de batterie BQ27441, capteur de distance VL53L1X, radio BLE, boutons
A et B et écran de la carte.

Un seul central se connecte à la fois : la liste des clients a 0 ou 1 nom, et A et B
ne font que changer de ligne dans cette liste. MENU ne fait rien. La trame d'annonce
est celle d'aioble : drapeaux, service 0x181A, nom complet et apparence « thermomètre »
(768).

Mesures valables sur batterie, USB débranché : avec l'USB, la jauge voit la charge
(courant positif). Le courant est négatif en décharge, le programme change son signe
pour afficher une consommation positive.

Sans jauge de batterie (BQ27441 absente, erreur E10), le programme le dit sur la console et
à l'écran au lieu de mesurer 0 mA, puis attend sans rien faire (RESET le relance).

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import asyncio
import struct
from time import sleep, ticks_diff, ticks_ms

from micropython import const
from steami import Battery, Buttons, Distance, Screen

ecran = Screen()
ecran.begin()  # en premier : l'image prend beaucoup de mémoire
batterie = Battery()
if not batterie.begin():
    print('Pas de jauge :', batterie.error())
    ecran.clear()
    ecran.title('BATTERIE')
    ecran.subtitle('Pas de jauge', batterie.error())
    ecran.show()
    while True:
        sleep(1)
distance = Distance()
boutons = Buttons()
boutons.begin()

import aioble  # noqa: E402  (après ecran.begin() : le tampon de l'écran est alloué d'un bloc)
import bluetooth  # noqa: E402

# UUID
UUID_SERVICE = bluetooth.UUID(0x181A)
UUID_DISTANCE = bluetooth.UUID(0x2A6E)
UUID_NOM = bluetooth.UUID('12345678-1234-5678-1234-56789abcdef0')
APPARENCE_THERMOMETRE = const(768)
INTERVALLE_ANNONCE_US = 250_000  # 250 ms
ATTENTE_NOM_MS = 5000

# Identité de la carte, d'après son adresse
ble = bluetooth.BLE()
ble.active(True)
suffixe = ''.join(f'{b:02X}' for b in ble.config('mac')[1][-2:])
nom_carte = f'STeaMi-{suffixe}'
print('Nom de la carte :', nom_carte)

dist = 0  # dernière distance lue, en mm
clients = []  # 0 ou 1 nom : un seul central à la fois
index_client = 0

# Service et caractéristiques BLE
service = aioble.Service(UUID_SERVICE)
car_distance = aioble.Characteristic(service, UUID_DISTANCE, read=True, notify=True)
car_nom = aioble.Characteristic(service, UUID_NOM, write=True, capture=True)
aioble.register_services(service)


async def mesurer_moyenne(duree_s, nom):
    """Moyenne du courant pendant duree_s secondes, une mesure toutes les 0,25 s."""
    valeurs = []
    debut = ticks_ms()
    while ticks_diff(ticks_ms(), debut) < duree_s * 1000:
        valeurs.append(-batterie.current())  # négatif en décharge : consommation positive
        await asyncio.sleep(0.25)
    moyenne = sum(valeurs) / len(valeurs) if valeurs else 0
    print(f'[{nom}] Moyenne {moyenne:.2f} mA')
    return moyenne


async def tache_capteur():
    """Lit la distance chaque seconde et la notifie au central."""
    global dist
    while True:
        dist = distance.read()
        car_distance.write(struct.pack('<h', int(dist)), send_update=True)
        await asyncio.sleep_ms(1000)


async def tache_peripherique():
    """Annonce, attend un central et le nom qu'il écrit."""
    global index_client
    while True:
        asyncio.create_task(mesurer_moyenne(0.25, 'Annonce'))
        async with await aioble.advertise(
            INTERVALLE_ANNONCE_US,
            name=nom_carte,
            services=[UUID_SERVICE],
            appearance=APPARENCE_THERMOMETRE,
        ) as connexion:
            print('Connexion de', connexion.device)

            nom_client = None
            try:
                asyncio.create_task(mesurer_moyenne(1, 'Connexion'))
                _, donnee = await car_nom.written(timeout_ms=ATTENTE_NOM_MS)
                nom_client = donnee.decode()
                clients.append(nom_client)
                print('Nom du client reçu :', nom_client)
            except asyncio.TimeoutError:
                print('Aucun nom de client reçu.')

            await connexion.disconnected(timeout_ms=None)
            if nom_client in clients:
                clients.remove(nom_client)
            index_client = 0


async def tache_affichage():
    while True:
        ecran.clear()
        ecran.title(nom_carte)
        if clients:
            ecran.menu(clients, index_client)
        else:
            ecran.text('Aucun appareil', 'CENTER')
        ecran.text(f'{dist}mm', 'S')
        ecran.show()
        await asyncio.sleep(0.1)


async def tache_boutons():
    """A et B changent de client ; MENU ne fait rien."""
    global index_client
    while True:
        a = boutons.was_pressed('A')
        b = boutons.was_pressed('B')
        if a and clients:
            index_client = (index_client + 1) % len(clients)
        if b and clients:
            index_client = (index_client - 1) % len(clients)
        await asyncio.sleep(0.1)


async def main():
    await asyncio.gather(tache_capteur(), tache_peripherique(), tache_affichage(), tache_boutons())


asyncio.run(main())
