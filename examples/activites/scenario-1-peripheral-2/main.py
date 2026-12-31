"""Activité « Scénario 1 : actionneur » (STeaMi-A).

Réseau de 3 cartes sans connexion : le capteur STeaMi-S annonce une distance, le relais
STeaMi-R la transforme en commande, l'actionneur STeaMi-A allume une LED. Les autres
cartes : scenario-1-peripheral-1 (capteur) et scenario-1-relay (relais), chacune dans son
dossier. Il faut 3 cartes pour essayer le scénario 1.

Cet actionneur écoute 500 ms. Quand un STeaMi-R annonce une commande d'un octet, il
allume 200 ms la LED verte (commande 1 : présence proche, au plus 300 mm) ou la LED rouge
(commande 0 : loin, ou rien à portée). Il garde aussi les distances (2 octets) des cartes
STeaMi qu'il entend directement. L'écran montre les 3 dernières cartes entendues et le
courant de la batterie ; la console série (`mpremote`) suit le scan et les commandes.

Matériel : jauge de batterie BQ27441, LED, radio BLE et écran de la carte.

Les trames sont celles des croquis Arduino de mêmes noms (nom complet, puis donnée
constructeur sans identifiant de fabricant, sans Flags) : des cartes MicroPython et
Arduino peuvent se mélanger dans un même scénario.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Si la radio ne répond pas (« BLE
timeout »), mettre à jour la pile sans fil de la carte
(https://wiki.steami.cc/docs/software/preparer/pile-radio) : après la mise à jour,
`bluetooth.BLE().active(True)` doit renvoyer True.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import asyncio
import struct
from time import ticks_ms

from steami import Battery, Led, Screen

ecran = Screen()
ecran.begin()  # en premier : l'image prend beaucoup de mémoire
batterie = Battery()
leds = Led()

import aioble  # noqa: E402  (après ecran.begin() : le tampon de l'écran est alloué d'un bloc)
import bluetooth  # noqa: E402

ble = bluetooth.BLE()
ble.active(True)

NOM_CARTE = 'STeaMi-A'
print('Nom de la carte :', NOM_CARTE)

DUREE_SCAN_MS = 500

cartes = {}  # {nom: (valeur, ticks_ms de la dernière réception)}
presence = None  # dernière commande reçue d'un relais, ou None
courant = 0  # courant moyen de la batterie, en mA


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
    return max((ecran.width - len(gabarit) * 8) // 2, 0)


async def tache_ble():
    global presence
    while True:
        print('Tâche BLE : début du scan...')
        async with aioble.scan(
            DUREE_SCAN_MS, interval_us=30000, window_us=30000, active=True
        ) as scanner:
            print('Tâche BLE : scan en cours...')
            async for resultat in scanner:
                nom = resultat.name()
                if nom and nom.startswith('STeaMi') and nom != NOM_CARTE:
                    donnee = donnee_constructeur(resultat.adv_data)
                    if donnee and len(donnee) == 2:
                        (distance,) = struct.unpack('h', donnee)
                        cartes[nom] = (distance, ticks_ms())
                        print(f'Reçu de {nom} : {distance} mm')
                    if donnee and len(donnee) == 1 and nom.startswith('STeaMi-R'):
                        presence = donnee
                        print(f'Présence reçue de {nom} : {presence}')

        await asyncio.sleep_ms(DUREE_SCAN_MS + 50)

        if presence is not None:
            if presence == b'\x01':
                leds.on(Led.GREEN)
                print('Présence détectée !')
            else:
                leds.on(Led.RED)
                print('Aucune présence détectée.')
            await asyncio.sleep_ms(200)
            leds.off()
            presence = None


async def tache_energie():
    global courant
    while True:
        courant = batterie.current()
        await asyncio.sleep(1)


async def tache_affichage():
    while True:
        ecran.clear()
        ecran.text(NOM_CARTE, 'N')

        recentes = sorted(cartes.items(), key=lambda c: c[1][1], reverse=True)[:3]

        # Une hauteur de texte plus une marge entre deux lignes
        y = ecran.u(36)
        pas = ecran.text_height() + ecran.u(2)
        for nom, (valeur, _) in recentes:
            ecran.text(f'{nom[-4:]}: {valeur}', (centrer_x('XXXX: XXX'), y))
            y += pas

        ecran.text(f'I: {courant:.1f} mA', (centrer_x('I: XX.X mA'), y + ecran.u(5)))
        ecran.show()
        await asyncio.sleep(0.5)


async def main():
    await asyncio.gather(tache_ble(), tache_affichage(), tache_energie())


asyncio.run(main())
