"""Activité « Consommation des annonces BLE ».

Mesure en boucle le courant moyen de la batterie (10 mesures, une toutes les 0,5 s,
après 1 s de stabilisation) :
  T     : témoin, radio allumée mais sans annonce ;
  ADV R : annonce BLE rapide (toutes les 100 ms, nom STM32WB55_FAST) ;
  ADV L : annonce BLE lente (toutes les 1 s, nom STM32WB55_SLOW).
Chaque annonce, non connectable, porte une valeur aléatoire (0 à 255) en donnée
constructeur : 2 octets petit-boutistes sans identifiant de fabricant, comme
`struct.pack("h", ...)`. Les 3 moyennes s'affichent à l'écran, puis la série
recommence 5 s plus tard.

Matériel : jauge de batterie BQ27441, radio BLE et écran de la carte.

Le témoin est pris radio allumée, sans annonce : le BLE est activé au démarrage, avant
le témoin.

Les annonces tournent dans une tâche asyncio pendant les mesures, et s'arrêtent à la
fin de chaque série : chaque mesure commence sans l'annonce précédente. L'annonce
dure plus longtemps que la fenêtre de mesure (environ 6 s), pour que toute la série
soit prise pendant l'annonce.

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

N_MESURES = 10  # nombre de mesures par série
DUREE_ANNONCE_MS = 10_000  # couvre la fenêtre de mesure (~6 s)

tache_annonce = None


async def mesurer_moyenne(avant=None, apres=None):
    """Moyenne de N_MESURES lectures du courant, une toutes les 0,5 s, après 1 s de
    stabilisation. `avant` et `apres` sont appelées avant et après la série."""
    valeurs = []
    if avant:
        avant()
    await asyncio.sleep(1)  # stabilisation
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


async def annoncer(nom, intervalle_us):
    """Annonce non connectable sous ce nom, avec une valeur aléatoire (0 à 255)."""
    trame = trame_annonce(nom, struct.pack('h', random.getrandbits(8)))
    try:
        await aioble.advertise(
            interval_us=intervalle_us,
            adv_data=trame,
            connectable=False,
            timeout_ms=DUREE_ANNONCE_MS,
        )
    except asyncio.TimeoutError:
        pass


def demarrer_annonce(nom, intervalle_us):
    global tache_annonce
    tache_annonce = asyncio.create_task(annoncer(nom, intervalle_us))


def arreter_annonce():
    if tache_annonce:
        tache_annonce.cancel()


def afficher_ecart(nom, courant, temoin):
    print(f"{nom}{courant:.2f} mA soit {courant - temoin:.2f} mA d'écart du témoin")


async def main():
    ble = bluetooth.BLE()
    ble.active(True)  # radio allumée dès le témoin, comme les annonces qui suivent
    while True:
        # Test 1 : témoin
        print('>> TÉMOIN (repos)')
        temoin = await mesurer_moyenne()
        print(f'[TÉMOIN] Consommation : {temoin:.2f} mA')

        # Test 2 : annonce rapide
        def annonce_rapide():
            print('>> Annonce rapide (intervalle 100 ms)')
            demarrer_annonce('STM32WB55_FAST', 100_000)

        rapide = await mesurer_moyenne(annonce_rapide, arreter_annonce)
        afficher_ecart('[ADV RAPIDE] Consommation : ', rapide, temoin)

        # Test 3 : annonce lente
        def annonce_lente():
            print('>> Annonce lente (intervalle 1 s)')
            demarrer_annonce('STM32WB55_SLOW', 1_000_000)

        lente = await mesurer_moyenne(annonce_lente, arreter_annonce)
        afficher_ecart('[ADV LENT] Consommation : ', lente, temoin)

        ecran.clear()
        show_lines(
            ecran,
            [f'T: {temoin:.1f} mA', f'ADV R: {rapide:.1f} mA', f'ADV L: {lente:.1f} mA'],
        )
        ecran.show()

        await asyncio.sleep(5)  # avant une nouvelle série de mesures
        ecran.clear()
        ecran.show()


asyncio.run(main())
