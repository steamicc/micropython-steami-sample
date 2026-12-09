"""Sous-menu BLE : RECEVOIR cherche les appareils BLE proches pendant 1 s et les montre un par
un (A/B pour passer de l'un à l'autre, MENU pour revenir) ; ÉMETTRE lance l'échange de distance
entre cartes STeaMi d'advertizing.py.

RECEVOIR se teste avec 1 carte (tout appareil BLE à portée apparaît). ÉMETTRE demande 2 cartes.

Comme le croquis Arduino : une recherche qui ne trouve rien affiche « Aucun résultat » (la
version d'origine plantait, car elle lisait le premier résultat avant de tester la liste), et
la recherche est active : elle lit aussi les noms envoyés dans les réponses de scan.
"""

import asyncio

import bluetooth
from advertizing import lancer_ble_adv
from pins import afficher_ligne, afficher_menu, attendre_bouton, boucler, ecran
from steami_screen import WHITE

import aioble

ble = bluetooth.BLE()
ble.active(True)
aioble.config(gap_name='STeaMi')

ELEMENTS = ['RECEVOIR', 'ÉMETTRE', 'QUITTER']


async def lancer_ble(index):
    if index == 0:
        print('BLE RECEVOIR')
        ecran.clear()
        ecran.text('SCAN BLE ... ', 'CENTER', WHITE)
        ecran.show()
        resultats = await ble_recevoir()
        await afficher_resultats(resultats)
    elif index == 1:
        print('BLE ÉMETTRE')
        await lancer_ble_adv()
        await asyncio.sleep(0.2)


async def menu_ble():
    print('--- BLE ---')

    index = 0
    afficher_menu('BLE', ELEMENTS, index)

    while True:
        bouton = await attendre_bouton()
        if bouton == 'A':
            index -= 1
        elif bouton == 'B':
            index += 1
        elif bouton == 'MENU':
            if ELEMENTS[index] == 'QUITTER':
                break
            await lancer_ble(index)
        index = boucler(index, len(ELEMENTS))
        afficher_menu('BLE', ELEMENTS, index)


async def ble_recevoir():
    print('DÉBUT DU SCAN BLE')
    resultats = []
    adresses_vues = set()
    async with aioble.scan(1000, interval_us=30000, window_us=30000, active=True) as scanner:
        async for resultat in scanner:
            # Retire les adresses MAC en double
            adresse = tuple(resultat.device.addr)
            if adresse not in adresses_vues:
                adresses_vues.add(adresse)
                resultats.append(resultat)

    print('FIN DU SCAN BLE')
    return resultats


async def afficher_resultats(resultats):
    print('RÉSULTATS DU SCAN BLE')

    if not resultats:
        print('Aucun résultat à afficher.')
        ecran.clear()
        ecran.title('RÉSULTATS', WHITE)
        afficher_ligne('Aucun résultat', 50)
        ecran.show()
        await asyncio.sleep(2)
        return

    index = 0
    while True:
        r = resultats[index]
        mac = ''.join(['%02x' % b for b in r.device.addr]).upper()
        print(f'{index + 1}/{len(resultats)} : {mac} rssi={r.rssi} nom={r.name()}')

        ecran.clear()
        ecran.title('RÉSULTATS', WHITE)
        afficher_ligne(f'{index + 1}/{len(resultats)}', 32)
        afficher_ligne('Adresse MAC :', 44)
        afficher_ligne(mac, 54)
        afficher_ligne(f'RSSI : {r.rssi}', 70)
        afficher_ligne(f'Nom : {r.name()}', 82)
        ecran.show()

        bouton = await attendre_bouton()
        if bouton == 'A':
            index -= 1
        elif bouton == 'B':
            index += 1
        elif bouton == 'MENU':
            break
        index = boucler(index, len(resultats))
