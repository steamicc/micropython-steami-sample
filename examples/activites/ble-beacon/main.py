"""Balise BLE.

La carte annonce en BLE son nom STeaMi-XXXX (fin de son adresse MAC) et sa température
dans les données fabricant d'une annonce non connectable. L'écran montre la température
et le nom annoncé. Une application de scan BLE (nRF Connect, LightBlue...) lit la trame.

Matériel : radio BLE, capteur de température (WSEN-HIDS sur V1a et V1b, BME280 sur V1c,
choisi par la couche `steami`) et écran de la carte (SSD1327 128x128 sur V1a et V1b,
GC9A01 240x240 sur V1c).

Trame d'annonce, la même octet pour octet qu'en Arduino (ble-beacon) :
  - drapeaux (0x01) : 0x06, LE General Discoverable, BR/EDR non pris en charge ;
  - nom complet (0x09) : « STeaMi-XXXX » (les deux derniers octets de l'adresse MAC) ;
  - données fabricant (0xFF) : l'identifiant 0xFFFF (réservé aux essais), puis la
    température x 100 (centièmes de degré) en int16 petit-boutiste.
Dans nRF Connect, une carte à 21,37 °C donne 0xFFFF comme fabricant et 0x5908 comme
données : 0x0859 = 2137.

À observer : la balise apparaît dans l'application sous son nom STeaMi-XXXX ; chauffer le
capteur avec un doigt change les données fabricant en moins d'une seconde.

Parcours de localisation BLE : c'est la première étape. La suivante, ble-rssi-proximity,
mesure la force du signal (RSSI) de telles annonces.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import asyncio
import struct

from steami import Screen, Temperature

# begin() en premier : l'image de l'écran demande un gros bloc de RAM.
ecran = Screen()
ecran.begin()
# Écran rond de 128 px (V1a, V1b) : des textes plus courts, pour tenir dans le cercle.
PETIT_ECRAN = ecran.width < 240

import aioble  # noqa: E402
import bluetooth  # noqa: E402

# === BLE ===
ble = bluetooth.BLE()
ble.active(True)

suffixe = ''.join(f'{b:02X}' for b in ble.config('mac')[1][-2:])
NOM_APPAREIL = f'STeaMi-{suffixe}'
print('Nom de la carte :', NOM_APPAREIL)

# === Capteur ===
capteur_temperature = Temperature()

# === Paramètres ===
INTERVALLE_ANNONCE_US = 200_000  # 200 ms entre deux annonces
DUREE_ANNONCE_MS = 500  # une annonce dure 500 ms par cycle
PERIODE_CAPTEUR_MS = 1000  # lecture du capteur chaque seconde

# Les données fabricant commencent par un identifiant de société de 16 bits.
# 0xFFFF est réservé par le Bluetooth SIG aux essais et aux prototypes.
ID_FABRICANT = 0xFFFF

# === État partagé ===
temperature = 0.0


def construire_trame(nom, temp_brute):
    """Construit la trame d'annonce : drapeaux, nom complet, données fabricant.

    Chaque champ : longueur (type + données), type, données.
    """
    trame = bytearray()

    # Drapeaux : 0x02 = LE General Discoverable, 0x04 = BR/EDR non pris en charge
    trame += bytes((2, 0x01, 0x06))

    # Nom complet
    nom_octets = nom.encode()
    trame += bytes((len(nom_octets) + 1, 0x09)) + nom_octets

    # Données fabricant, petit-boutistes : identifiant (uint16) puis température (int16)
    donnees = struct.pack('<Hh', ID_FABRICANT, temp_brute)
    trame += bytes((len(donnees) + 1, 0xFF)) + donnees

    return trame


async def tache_capteur():
    """Lit la température chaque seconde."""
    global temperature
    while True:
        valeur = capteur_temperature.read()
        # read() renvoie nan quand aucun capteur ne répond : garder la dernière valeur.
        if valeur == valeur:
            temperature = valeur
        await asyncio.sleep_ms(PERIODE_CAPTEUR_MS)


async def tache_ble():
    """Annonce le nom de la carte et la température."""
    while True:
        # La température passe en int16 (x 100 pour garder 2 décimales).
        trame = construire_trame(NOM_APPAREIL, int(temperature * 100))
        try:
            await aioble.advertise(
                interval_us=INTERVALLE_ANNONCE_US,
                adv_data=trame,
                connectable=False,
                timeout_ms=DUREE_ANNONCE_MS,
            )
        except asyncio.TimeoutError:
            pass  # normal : fin de l'annonce non connectable
        await asyncio.sleep_ms(100)


async def tache_affichage():
    """Met l'écran à jour."""
    while True:
        ecran.clear()
        ecran.title('BALISE BLE')
        ecran.value(f'{temperature:.1f}', unit='C')
        ecran.subtitle(NOM_APPAREIL, 'En annonce' if PETIT_ECRAN else 'Annonce en cours')
        ecran.show()
        await asyncio.sleep_ms(500)


async def main():
    await asyncio.gather(tache_capteur(), tache_ble(), tache_affichage())


asyncio.run(main())
