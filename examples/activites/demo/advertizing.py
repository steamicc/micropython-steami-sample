"""BLE ÉMETTRE : chaque carte annonce sa distance mesurée et affiche celles des autres cartes
STeaMi proches ; MENU revient au menu BLE.

Il faut au moins 2 cartes pour voir un échange. Le nom du fichier garde l'orthographe
« advertizing » du croquis Arduino.

Format sur l'air, le même que le croquis Arduino pour qu'une carte MicroPython et une carte
Arduino se comprennent : une annonce non connectable avec le nom complet « STeaMi-XXXX »
(XXXX : les 2 derniers octets de l'adresse BLE, type 0x09) puis une donnée fabricant (0xFF)
de 2 octets : la distance en mm, entier signé de 16 bits petit-boutiste, sans identifiant de
société (-1 quand le capteur ne voit rien).

Quatre tâches asyncio : capteur (une mesure par seconde), BLE (recherche 200 ms, pause
250 ms, annonce 200 ms, pause 200 ms), affichage (toutes les 200 ms) et bouton (MENU arrête
tout). Comme Arduino, la console série affiche des mm (l'original écrivait « cm »).
"""

import asyncio
import struct
from time import ticks_ms

import bluetooth
from pins import boutons, distance, ecran
from steami_screen import WHITE

import aioble

# === Initialisation BLE ===
ble = bluetooth.BLE()
ble.active(True)

suffixe = ''.join(f'{b:02X}' for b in ble.config('mac')[1][-2:])
nom_carte = f'STeaMi-{suffixe}'
print('Nom de la carte :', nom_carte)

# === Paramètres du BLE ===
DUREE_SCAN_MS = 200  # durée de la recherche
DUREE_ANNONCE_MS = 200  # durée de l'annonce

# === Données locales et des autres appareils ===
distance_locale = 0
cartes = {}  # {nom: (distance, ticks_ms de la dernière réception)}


# === Fonctions auxiliaires ===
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
    # Cellules de 8 px de large sur les deux écrans
    return max((ecran.width - len(gabarit) * 8) // 2, 0)


def texte_en(texte, x, y):
    # y en pixels réels : police 8x8 sur 128 px, Spleen 8x16 sur 240 px
    ecran.text(texte, (x, y), WHITE)


# === Tâches ===
async def tache_capteur():
    global distance_locale
    try:
        while True:
            distance_locale = distance.read()
            await asyncio.sleep(1)
    except asyncio.CancelledError:
        print('Tâche capteur annulée.')
        return


async def tache_ble():
    try:
        while True:
            print('Tâche BLE : début du scan...')
            async with aioble.scan(
                DUREE_SCAN_MS, interval_us=30000, window_us=30000, active=True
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

            await asyncio.sleep_ms(DUREE_SCAN_MS + 50)

            print('Tâche BLE : annonce en cours...')
            trame = trame_annonce(nom_carte, struct.pack('<h', distance_locale))
            try:
                await aioble.advertise(
                    interval_us=150_000,
                    adv_data=trame,
                    connectable=False,
                    timeout_ms=DUREE_ANNONCE_MS,
                )
                print('Annonce terminée.')
            except asyncio.TimeoutError:
                print('Annonce expirée.')
            await asyncio.sleep_ms(200)
    except asyncio.CancelledError:
        print('Tâche BLE annulée.')
        return


async def tache_affichage():
    try:
        while True:
            ecran.clear()
            ecran.title(nom_carte, WHITE)
            texte_en(f'Moi : {distance_locale}', centrer_x('Moi : XXX'), ecran.u(32))
            recentes = sorted(cartes.items(), key=lambda c: c[1][1], reverse=True)[:4]
            # Une ligne toutes les hauteurs de cellule + 2k px (10 sur 128 px, 20 sur 240 px)
            pas = ecran.text_height() + 2 * ecran.k
            y = ecran.u(50)
            for nom, (mm, _) in recentes:
                texte_en(f'{nom[-4:]}: {mm}', centrer_x('XXXX: XXX'), y)
                y += pas
            ecran.show()
            await asyncio.sleep(0.2)
    except asyncio.CancelledError:
        print('Tâche affichage annulée.')
        return


async def tache_bouton(taches):
    while True:
        if boutons.was_pressed('MENU'):
            print('Bouton MENU appuyé. Annulation des tâches...')
            for t in taches:
                t.cancel()
            break
        await asyncio.sleep_ms(50)


async def lancer_ble_adv():
    capteur = asyncio.create_task(tache_capteur())
    radio = asyncio.create_task(tache_ble())
    affichage = asyncio.create_task(tache_affichage())
    bouton = asyncio.create_task(tache_bouton([capteur, radio, affichage]))

    try:
        await asyncio.gather(capteur, radio, affichage, bouton)
    except asyncio.CancelledError:
        print('Tâche principale annonce BLE annulée.')
