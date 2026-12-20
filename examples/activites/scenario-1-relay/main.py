"""Activité « Scénario 1 : relais » (STeaMi-R).

Réseau de 3 cartes sans connexion : le capteur STeaMi-S annonce une distance, le relais
STeaMi-R la transforme en commande, l'actionneur STeaMi-A allume une LED. Les autres
cartes : scenario-1-peripheral-1 (capteur) et scenario-1-peripheral-2 (actionneur),
chacune dans son dossier. Il faut 3 cartes pour essayer le scénario 1.

Ce relais écoute 500 ms les annonces des cartes STeaMi qui portent une distance (2 octets)
et retient la dernière reçue d'un STeaMi-S. Il en tire une commande d'un octet : 1 (LED
verte) jusqu'à 300 mm, 0 (LED rouge) au-delà ou quand le capteur ne voit rien (-1,
« loin »), et l'annonce 500 ms sous son nom. L'écran montre les 3 dernières cartes
entendues et le courant de la batterie ; la console série (`mpremote`) suit le scan et les
annonces.

Différence avec Arduino : le croquis Arduino scenario-1-relay classe encore -1 comme
« proche » (commande 1), voir https://github.com/steamicc/arduino-steami-sample/issues/131.
Ici, -1 donne la commande 0, « loin ».

Matériel : jauge de batterie BQ27441, LED, radio BLE et écran de la carte.

Les trames sont celles des croquis Arduino de mêmes noms (nom complet, puis donnée
constructeur sans identifiant de fabricant, sans Flags) : des cartes MicroPython et
Arduino peuvent se mélanger dans un même scénario.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Si la radio ne répond pas (« BLE timeout »),
mettre à jour la pile sans fil de la carte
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

NOM_CARTE = 'STeaMi-R'
print('Nom de la carte :', NOM_CARTE)

DUREE_SCAN_MS = 500
DUREE_ANNONCE_MS = 500
SEUIL_MM = 300  # au-delà : commande 0 « loin »

cartes = {}  # {nom: (distance, ticks_ms de la dernière réception)}
distance_relayee = None  # dernière distance reçue d'un STeaMi-S, ou None
courant = 0  # courant moyen de la batterie, en mA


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
    return max((ecran.width - len(gabarit) * 8) // 2, 0)


async def tache_ble():
    global distance_relayee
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
                        if nom.startswith('STeaMi-S'):
                            distance_relayee = distance

        await asyncio.sleep_ms(DUREE_SCAN_MS + 50)

        print('Tâche BLE : annonce en cours...')
        if distance_relayee is not None:
            if distance_relayee < 0 or distance_relayee > SEUIL_MM:  # -1 : rien à portée
                commande = struct.pack('b', 0)
                leds.on(Led.RED)
            else:
                commande = struct.pack('b', 1)
                leds.on(Led.GREEN)
            trame = trame_annonce(NOM_CARTE, commande)
            try:
                await aioble.advertise(
                    interval_us=150_000,
                    adv_data=trame,
                    connectable=False,
                    timeout_ms=DUREE_ANNONCE_MS,
                )
                print('Annonce terminée.')
            except asyncio.TimeoutError:
                print('Annonce expirée (non connectable).')
            finally:
                leds.off()
                distance_relayee = None
            await asyncio.sleep_ms(200)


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
