"""Activité « Dialogue entre cartes STeaMi en BLE, côté central ».

L'autre carte fait tourner ble-steami-talk-peripheral (une autre carte peut en faire
tourner la version Arduino : mêmes UUID).

La carte, nommée Client- suivi des 2 derniers octets de son adresse, cherche en boucle
(scans de 1 s) les cartes STeaMi-xxxx et les liste dans un menu : A descend, B remonte,
MENU se connecte à la carte choisie. Connectée, elle écrit son nom dans la
caractéristique 12345678-1234-5678-1234-56789abcdef0 du service 0x181A, puis lit chaque
seconde la distance (caractéristique 0x2A6E, int16 petit-boutiste, en mm) et l'affiche.
MENU se déconnecte et relance la recherche.

Matériel : radio BLE, boutons A, B et MENU et écran de la carte.

Si la connexion échoue, le programme reprend la recherche ; la console série
(`mpremote`) détaille chaque étape (« Connexion à », « Délai de connexion écoulé »,
« Échec de la découverte du service », « Déconnecté »).

Si la radio ne répond pas (« BLE timeout »), mettre à jour la pile sans fil de la carte
(https://steamicc.github.io/steami-tools/webusb-wireless-stack/index.html) : après la
mise à jour, `bluetooth.BLE().active(True)` doit renvoyer True.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import asyncio
import struct

from steami import Buttons, Screen

ecran = Screen()
ecran.begin()  # en premier : l'image prend beaucoup de mémoire
boutons = Buttons()
boutons.begin()

import aioble  # noqa: E402  (après ecran.begin() : le tampon de l'écran est alloué d'un bloc)
import bluetooth  # noqa: E402

# UUID
UUID_SERVICE = bluetooth.UUID(0x181A)
UUID_DISTANCE = bluetooth.UUID(0x2A6E)
UUID_NOM = bluetooth.UUID('12345678-1234-5678-1234-56789abcdef0')

# Identité du central, d'après son adresse
ble = bluetooth.BLE()
ble.active(True)
suffixe = ''.join(f'{b:02X}' for b in ble.config('mac')[1][-2:])
nom_carte = f'Client-{suffixe}'
print('Nom du central :', nom_carte)

appareils = []  # résultats du dernier scan complet : le menu
choix = 0
scan_actif = True
connexion_active = None


def afficher_menu(noms, index):
    if not noms:
        ecran.text('Aucun appareil', 'CENTER')
    else:
        # Sans le préfixe commun : sur 240 px, "> STeaMi-XXXX" serait coupé
        noms = [n[len('STeaMi-') :] if n.startswith('STeaMi-') else n for n in noms]
        ecran.menu(noms, index)


async def tache_affichage():
    while True:
        if scan_actif:
            ecran.clear()
            ecran.text(nom_carte, 'N')
            afficher_menu([a.name() for a in appareils], choix)
            ecran.show()
        await asyncio.sleep(0.1)


async def tache_boutons():
    global choix, scan_actif, connexion_active
    while True:
        a = boutons.was_pressed('A')
        b = boutons.was_pressed('B')
        menu = boutons.was_pressed('MENU')
        if a and appareils:
            choix = (choix + 1) % len(appareils)
        if b and appareils:
            choix = (choix - 1) % len(appareils)
        if menu:
            if scan_actif:
                if not appareils:
                    print('Aucun appareil trouvé.')
                else:
                    scan_actif = False
                    cible = appareils[choix]
                    print(f'Connexion à {cible.name()} @ {cible.device.addr_hex()}')
                    asyncio.create_task(connecter(cible.device, cible.name()))
            else:
                if connexion_active:
                    print('Déconnexion...')
                    await connexion_active.disconnect()
                    connexion_active = None
                scan_actif = True
        await asyncio.sleep(0.1)


async def connecter(appareil, nom):
    """Connexion, envoi du nom, puis lecture de la distance chaque seconde."""
    global connexion_active, scan_actif
    try:
        connexion = await appareil.connect(timeout_ms=5000)
        connexion_active = connexion
    except asyncio.TimeoutError:
        print('Délai de connexion écoulé')
        scan_actif = True
        return

    async with connexion:
        try:
            service = await connexion.service(UUID_SERVICE)
            car_distance = await service.characteristic(UUID_DISTANCE)
            car_nom = await service.characteristic(UUID_NOM)
            await car_nom.write(nom_carte.encode())
            print('Nom envoyé :', nom_carte)
        except Exception as e:
            print('Échec de la découverte du service :', e)
            scan_actif = True
            return

        while connexion.is_connected() and not scan_actif:
            try:
                brut = await car_distance.read()
                (mm,) = struct.unpack('<h', brut)
                print('Distance:', mm)
                ecran.clear()
                ecran.text(nom, 'N')
                ecran.text(f'{mm} mm', 'CENTER')
                ecran.show()
            except Exception as e:
                print('Erreur de lecture :', e)
                break
            await asyncio.sleep(1)

        print('Déconnecté')
        connexion_active = None
        scan_actif = True


async def tache_scan():
    """Scans de 1 s, une pause de 0,1 s, et ainsi de suite."""
    global appareils, choix
    while True:
        if scan_actif:
            print('--- Scan en cours ---')
            trouves = []
            async with aioble.scan(
                1000, interval_us=30000, window_us=30000, active=True
            ) as scanner:
                async for resultat in scanner:
                    nom = resultat.name()
                    if nom and nom.startswith('STeaMi'):
                        if resultat.device not in [t.device for t in trouves]:
                            print(f'Trouvé : {nom}')
                            trouves.append(resultat)
            # Le choix est recadré quand la liste rétrécit
            appareils = trouves
            choix = min(choix, len(appareils) - 1) if appareils else 0
        await asyncio.sleep(0.1)


async def main():
    await asyncio.gather(tache_scan(), tache_affichage(), tache_boutons())


asyncio.run(main())
