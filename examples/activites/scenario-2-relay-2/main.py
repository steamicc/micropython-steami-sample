"""Activité « Scénario 2 : second relais » (STeaMi-R2).

Réseau de 4 cartes sans connexion : le capteur STeaMi-S annonce une distance, deux relais
la transforment en code puis le font suivre, l'actionneur STeaMi-A allume une LED. Les
autres cartes : scenario-2-peripheral-1 (capteur), scenario-2-relay-1 (STeaMi-R1) et
scenario-2-peripheral-2 (actionneur), chacune dans son dossier. Il faut 4 cartes pour
essayer le scénario 2.

Ce relais écoute 500 ms le code d'un octet d'un STeaMi-R (en pratique R1), allume la LED
qui lui correspond (0 rouge, 1 verte, sinon bleue) et réannonce ce code 500 ms sous son
nom. Tout code autre que 0 et 1 est réannoncé comme 2. L'écran montre le courant de la
batterie et les 4 dernières cartes entendues (distance, ou code reçu d'un relais) ; la
console série (`mpremote`) suit le scan et les annonces.

Attention : le code 0 veut dire « proche » dans ce scénario, et « loin » dans le scénario 1
(scenario-1-*). Ne pas faire tourner les deux scénarios à portée l'un de l'autre.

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

NOM_CARTE = 'STeaMi-R2'
print('Nom de la carte :', NOM_CARTE)

DUREE_SCAN_MS = 500
DUREE_ANNONCE_MS = 500

cartes = {}  # {nom: (valeur, ticks_ms de la dernière réception)}
presence = None  # dernier code reçu d'un relais, ou None
courant = 0.0  # courant moyen de la batterie, en mA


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
    global presence
    while True:
        print('Tâche BLE : scan en cours...')
        async with aioble.scan(
            DUREE_SCAN_MS, interval_us=30000, window_us=30000, active=True
        ) as scanner:
            async for resultat in scanner:
                nom = resultat.name()
                if nom and nom.startswith('STeaMi') and nom != NOM_CARTE:
                    donnee = donnee_constructeur(resultat.adv_data)
                    if donnee and len(donnee) == 2:
                        (distance,) = struct.unpack('h', donnee)
                        cartes[nom] = (distance, ticks_ms())
                        print(f'Reçu de {nom} : {distance} mm')
                    if donnee and len(donnee) == 1 and nom.startswith('STeaMi-R'):
                        (presence,) = struct.unpack('b', donnee)
                        cartes[nom] = (presence, ticks_ms())
                        print(f'Présence reçue de {nom} : {presence}')

        await asyncio.sleep_ms(DUREE_SCAN_MS + 50)

        if presence is not None:
            print(f'{NOM_CARTE} annonce la présence : {presence}')
            if presence == 0:
                code = struct.pack('b', 0)
                leds.on(Led.RED)
            elif presence == 1:
                code = struct.pack('b', 1)
                leds.on(Led.GREEN)
            else:
                code = struct.pack('b', 2)
                leds.on(Led.BLUE)
            trame = trame_annonce(NOM_CARTE, code)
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
            finally:
                leds.off()
                presence = None

        await asyncio.sleep_ms(200)


async def tache_affichage():
    global courant
    while True:
        # Lecture du courant de la batterie
        try:
            courant = batterie.current()
        except Exception as e:
            print('Erreur lecture énergie :', e)
            courant = 0.0

        ecran.clear()
        ecran.text(NOM_CARTE, 'N')
        ecran.text(f'E:{courant:.2f} mA', (centrer_x('E:000.00 mA'), ecran.u(34)))

        # Cartes entendues récemment
        recentes = sorted(cartes.items(), key=lambda c: c[1][1], reverse=True)[:4]

        # Une hauteur de texte plus une marge entre deux lignes
        y = ecran.u(48)
        pas = ecran.text_height() + ecran.u(2)
        for nom, (valeur, _) in recentes:
            ecran.text(f'{nom[-4:]}: {valeur}', (centrer_x('XXXX: XXX'), y))
            y += pas

        ecran.show()
        await asyncio.sleep(0.5)


async def main():
    await asyncio.gather(tache_ble(), tache_affichage())


asyncio.run(main())
