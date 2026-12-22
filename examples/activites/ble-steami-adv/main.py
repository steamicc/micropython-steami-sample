"""Activité « Réseau de cartes qui partagent leur distance en BLE ».

Chaque carte mesure une distance avec son capteur VL53L1X, l'annonce en BLE sous le nom
STeaMi- suivi des 2 derniers octets de son adresse, écoute les autres cartes STeaMi et
affiche sa distance et celles des 4 cartes entendues le plus récemment.

Matériel : capteur de distance VL53L1X, radio BLE et écran de la carte. Il faut au moins
2 cartes pour voir un échange ; toutes font tourner le même programme (la version Arduino
aussi : même trame).

Cycle radio, répété : 200 à 711 ms d'écoute, au hasard, 250 ms de pause, 200 ms d'annonce non connectable
(toutes les 30 ms), 200 ms de pause. Sans ce hasard, deux cartes démarrées ensemble
annonceraient en même temps et pourraient ne jamais s'entendre. La trame est le nom complet (0x09), puis des
données fabricant (0xFF) de 2 octets : la distance en mm, int16 petit-boutiste, sans
identifiant de fabricant (-1 quand le capteur ne voit rien). La console série
(`mpremote`) affiche chaque distance reçue, en mm.

Si la radio ne répond pas (« BLE timeout »), mettre à jour la pile sans fil de la carte
(https://wiki.steami.cc/docs/software/preparer/pile-radio) : après la
mise à jour, `bluetooth.BLE().active(True)` doit renvoyer True.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import asyncio
import random
import struct
from time import ticks_ms

from steami import Distance, Screen

ecran = Screen()
ecran.begin()  # en premier : l'image prend beaucoup de mémoire
capteur = Distance()

import aioble  # noqa: E402  (après ecran.begin() : le tampon de l'écran est alloué d'un bloc)
import bluetooth  # noqa: E402

ble = bluetooth.BLE()
ble.active(True)
suffixe = ''.join(f'{b:02X}' for b in ble.config('mac')[1][-2:])
nom_carte = f'STeaMi-{suffixe}'
print('Nom de la carte :', nom_carte)

# Durées du cycle radio
DUREE_ECOUTE_MS = 200  # au moins, plus 0 à 511 ms au hasard (ALEA_BITS)
ALEA_BITS = 9
DUREE_ANNONCE_MS = 200
INTERVALLE_ANNONCE_US = 30_000  # 30 ms : plusieurs annonces par cycle, car certaines se perdent

distance_locale = 0  # en mm
cartes = {}  # {nom: (distance en mm, ticks_ms de la dernière réception)}


def trame_annonce(nom, donnee):
    """Trame d'annonce : le nom complet (0x09), puis la donnée constructeur (0xFF)."""
    nom_octets = nom.encode()
    trame = bytearray(bytes((len(nom_octets) + 1, 0x09)) + nom_octets)
    trame += bytes((len(donnee) + 1, 0xFF)) + donnee
    return trame


def donnee_constructeur(trame):
    """La donnée constructeur (0xFF) d'une trame reçue, ou None."""
    i = 0
    while i < len(trame):
        longueur = trame[i]
        if longueur == 0:
            break
        if trame[i + 1] == 0xFF:
            return trame[i + 2 : i + 1 + longueur]
        i += 1 + longueur
    return None


def centrer_x(gabarit):
    """x qui centre un texte de la longueur de gabarit (8 px par caractère)."""
    return (ecran.width - len(gabarit) * 8) // 2


async def tache_ble():
    while True:
        print('Tâche BLE : début du scan...')
        async with aioble.scan(
            DUREE_ECOUTE_MS + random.getrandbits(ALEA_BITS),
            interval_us=30000,
            window_us=30000,
            active=True,
        ) as scanner:
            print('Tâche BLE : scan en cours...')
            async for resultat in scanner:
                nom = resultat.name()
                if nom and nom.startswith('STeaMi') and nom != nom_carte:
                    donnee = donnee_constructeur(resultat.adv_data)
                    if donnee and len(donnee) == 2:
                        (mm,) = struct.unpack('<h', donnee)
                        cartes[nom] = (mm, ticks_ms())
                        print(f'Reçu de {nom} : {mm} mm')

        await asyncio.sleep_ms(DUREE_ECOUTE_MS + 50)

        print('Tâche BLE : annonce en cours...')
        trame = trame_annonce(nom_carte, struct.pack('<h', int(distance_locale)))
        try:
            await aioble.advertise(
                interval_us=INTERVALLE_ANNONCE_US,
                adv_data=trame,
                connectable=False,
                timeout_ms=DUREE_ANNONCE_MS,
            )
        except asyncio.TimeoutError:
            print('Annonce expirée (non connectable).')

        await asyncio.sleep_ms(200)


async def tache_capteur():
    global distance_locale
    while True:
        distance_locale = capteur.read()  # en mm ; -1 sans mesure
        await asyncio.sleep(1)


async def tache_affichage():
    while True:
        ecran.clear()

        # Nom de la carte et distance locale
        ecran.text(nom_carte, 'N')
        ecran.text(f'Moi : {distance_locale}', (centrer_x('Moi : XXX'), ecran.u(34)))

        # Les cartes entendues le plus récemment
        recentes = sorted(cartes.items(), key=lambda c: c[1][1], reverse=True)[:4]
        y = ecran.u(50)
        hauteur_ligne = ecran.text_height() + ecran.u(2)
        for nom, (mm, _) in recentes:
            ecran.text(f'{nom[-4:]}: {mm}', (centrer_x('XXXX: XXX'), y))
            y += hauteur_ligne

        ecran.show()
        # Une fois par seconde, comme la mesure : dessiner bloque la radio, et des dessins
        # plus fréquents effacent en partie le hasard de l'écoute
        await asyncio.sleep(1)


async def main():
    await asyncio.gather(tache_capteur(), tache_ble(), tache_affichage())


asyncio.run(main())
