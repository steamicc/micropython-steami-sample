"""Activité « Consommation du scan et des annonces BLE ».

Mesure en boucle le courant moyen de la batterie (10 mesures, une toutes les 0,5 s) :
  T : témoin, sans scan ni annonce ;
  S : pendant un scan actif, qui affiche sur la console série la valeur reçue des
      autres cartes STeaMi-xxxx ;
  A : pendant une annonce non connectable (toutes les 150 ms) qui envoie une valeur
      aléatoire de 0 à 100.
S et A commencent par 2 s de stabilisation. L'écran affiche le nom de la carte,
STeaMi- suivi des 2 derniers octets de son adresse, et les 3 moyennes.

Matériel : jauge de batterie BQ27441, radio BLE et écran de la carte.

Format de l'annonce : le nom complet (0x09), puis la donnée constructeur (0xFF) de
2 octets, un int16 petit-boutiste sans identifiant de fabricant. Les cartes MicroPython
et Arduino se comprennent.

Le scan et l'annonce tournent dans une tâche asyncio pendant les mesures, et s'arrêtent
à la fin de la série : S et A sont bien prises pendant le scan et pendant l'annonce.

Mesures valables sur batterie, USB débranché : avec l'USB, la jauge voit la charge
(courant positif). Le courant est négatif en décharge, le programme change son signe
pour afficher une consommation positive.

Sans jauge de batterie (BQ27441 absente, erreur E10), le programme le dit sur la console et
à l'écran au lieu de mesurer 0 mA, puis attend sans rien faire (RESET le relance).

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import asyncio
from time import sleep
import random
import struct

from show_lines import show_lines
from steami import Battery, Screen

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

import aioble  # noqa: E402  (après ecran.begin() : le tampon de l'écran est alloué d'un bloc)
import bluetooth  # noqa: E402

DUREE_SCAN_S = 20  # le scan est arrêté à la fin de la mesure
DUREE_ANNONCE_MS = 20000  # l'annonce couvre toute la fenêtre de mesure (~7 s)
N_MESURES = 10  # nombre de mesures pour la moyenne

ble = bluetooth.BLE()
ble.active(True)
suffixe = ''.join(f'{b:02X}' for b in ble.config('mac')[1][-2:])
nom_carte = f'STeaMi-{suffixe}'
print('Nom de la carte :', nom_carte)

valeur_annonce = 0


async def mesurer_moyenne(avant=None, apres=None):
    """Moyenne de N_MESURES lectures du courant, une toutes les 0,5 s. Quand `avant`
    est donnée, la série commence par 2 s de stabilisation."""
    valeurs = []
    if avant:
        avant()
        await asyncio.sleep(2)  # stabilisation
    for _ in range(N_MESURES):
        valeurs.append(-batterie.current())  # négatif en décharge : consommation positive
        await asyncio.sleep(0.5)
    if apres:
        apres()
    return sum(valeurs) / len(valeurs)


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


async def tache_scan():
    """Scan actif : affiche la valeur reçue des autres cartes STeaMi-xxxx."""
    async with aioble.scan(
        DUREE_SCAN_S * 1000, interval_us=30000, window_us=30000, active=True
    ) as scanner:
        async for resultat in scanner:
            nom = resultat.name()
            if nom and nom.startswith('STeaMi') and nom != nom_carte:
                donnee = donnee_constructeur(resultat.adv_data)
                if donnee and len(donnee) == 2:
                    (valeur,) = struct.unpack('h', donnee)
                    print(f'Reçu de {nom} : {valeur}')


async def tache_annonce():
    """Annonce non connectable, avec une valeur aléatoire de 0 à 100."""
    trame = trame_annonce(nom_carte, struct.pack('h', valeur_annonce))
    try:
        await aioble.advertise(
            interval_us=150_000, adv_data=trame, connectable=False, timeout_ms=DUREE_ANNONCE_MS
        )
    except asyncio.TimeoutError:
        pass


def afficher_ecart(nom, courant, temoin):
    print(f"{nom}{courant:.2f} mA soit {courant - temoin:.2f} mA d'ecart du temoin")


async def main():
    while True:
        print('Tâche BLE : début du scan...')

        # Témoin
        ecran.clear()
        show_lines(ecran, ['Mesure en', 'cours ...'])
        ecran.show()
        temoin = await mesurer_moyenne()
        print(f'[Conso TEMOIN] {temoin:.2f} mA')

        # Réception : le scan tourne pendant la mesure
        tache = None

        def debut_scan():
            nonlocal tache
            print('>> SCAN : début')
            tache = asyncio.create_task(tache_scan())

        def fin_scan():
            print('>> SCAN : fin')
            tache.cancel()

        scan = await mesurer_moyenne(debut_scan, fin_scan)
        afficher_ecart('[Conso SCAN] ', scan, temoin)
        await asyncio.sleep(1)

        # Émission : l'annonce tourne pendant la mesure
        def debut_annonce():
            nonlocal tache
            global valeur_annonce
            print('>> ADV : début')
            valeur_annonce = random.getrandbits(8) % 101  # 0 à 100
            tache = asyncio.create_task(tache_annonce())

        def fin_annonce():
            print('>> ADV : fin')
            tache.cancel()
            print(f'Annonce terminée. Valeur aléatoire envoyée : {valeur_annonce}')

        annonce = await mesurer_moyenne(debut_annonce, fin_annonce)
        afficher_ecart('[Conso ADV] ', annonce, temoin)
        await asyncio.sleep(2)

        ecran.clear()
        show_lines(
            ecran,
            [
                nom_carte,
                f'T : {temoin:.2f} mA',
                f'S : {scan:.2f} mA',
                f'A : {annonce:.2f} mA',
            ],
        )
        ecran.show()

        await asyncio.sleep(5)  # avant la prochaine série
        ecran.clear()
        ecran.show()


asyncio.run(main())
