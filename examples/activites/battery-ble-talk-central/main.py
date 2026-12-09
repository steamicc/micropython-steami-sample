"""Activité « Consommation d'une connexion BLE, côté central ».

L'autre carte fait tourner battery-ble-talk-peripheral.

La carte, nommée Client- suivi des 2 derniers octets de son adresse, cherche en
boucle (scans de 1 s) les cartes STeaMi-xxxx et les liste dans un menu : A descend,
B remonte, MENU se connecte à la carte choisie. Connectée, elle écrit son nom dans la
caractéristique 12345678-1234-5678-1234-56789abcdef0 du service 0x181A, puis lit
chaque seconde la distance (caractéristique 0x2A6E, int16 petit-boutiste, en mm) et
l'affiche. MENU se déconnecte et relance la recherche.

Matériel : jauge de batterie BQ27441, radio BLE, boutons A, B et MENU et écran.

La console série donne le courant moyen de la batterie (une mesure toutes les 0,25 s)
pendant chaque scan (1 s), pendant la connexion (5 s) et, connectée, pendant chaque
seconde de lecture. Une série ne démarre pas tant que la précédente du même nom n'est
pas terminée.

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

from steami import Battery, Buttons, Screen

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
mesures_en_cours = set()


async def mesurer_moyenne(nom, duree_s):
    """Moyenne du courant pendant duree_s secondes, une mesure toutes les 0,25 s."""
    valeurs = []
    debut = ticks_ms()
    while ticks_diff(ticks_ms(), debut) < duree_s * 1000:
        valeurs.append(-batterie.current())  # négatif en décharge : consommation positive
        await asyncio.sleep(0.25)
    moyenne = sum(valeurs) / len(valeurs) if valeurs else 0
    print(f'[{nom}] Moyenne {moyenne:.2f} mA')
    return moyenne


async def serie(nom, duree_s):
    try:
        await mesurer_moyenne(nom, duree_s)
    finally:
        mesures_en_cours.discard(nom)


def lancer_serie(nom, duree_s):
    """Démarre une série de mesures, sauf si une série du même nom est en cours."""
    if nom not in mesures_en_cours:
        mesures_en_cours.add(nom)
        asyncio.create_task(serie(nom, duree_s))


def afficher_menu(noms, index):
    if not noms:
        ecran.text('Aucun appareil', 'CENTER')
    else:
        ecran.menu(noms, index)


async def tache_affichage():
    while True:
        if scan_actif:
            ecran.clear()
            ecran.title(nom_carte)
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
        lancer_serie('Connexion', 5)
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
            print('Nom envoye :', nom_carte)
        except Exception:
            print('Échec de la découverte du service')
            scan_actif = True
            return

        while connexion.is_connected() and not scan_actif:
            try:
                lancer_serie('Connecte', 1)
                brut = await car_distance.read()
                (mm,) = struct.unpack('<h', brut)
                print('Distance:', mm)
                ecran.clear()
                ecran.title(nom)
                ecran.text(f'{mm} mm', 'CENTER')
                ecran.show()
            except Exception:
                print('Erreur de lecture')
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
            lancer_serie('Scan', 1)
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
