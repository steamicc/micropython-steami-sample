"""Activité « Scénario 2 : actionneur » (STeaMi-A).

Réseau de 4 cartes sans connexion : le capteur STeaMi-S annonce une distance, deux relais
la transforment en code puis le font suivre, l'actionneur STeaMi-A allume une LED. Les
autres cartes : scenario-2-peripheral-1 (capteur), scenario-2-relay-1 (STeaMi-R1) et
scenario-2-relay-2 (STeaMi-R2), chacune dans son dossier. Il faut 4 cartes pour essayer
le scénario 2 : le chaînage des deux relais est le sujet, chaque relais se met à la
portée du précédent.

Cet actionneur écoute 500 ms le code d'un octet de STeaMi-R2 et allume 200 ms la LED
rouge (0 : sous 300 mm), verte (1 : de 300 à 600 mm) ou bleue (2 : au-delà de 600 mm, ou
rien à portée). Il garde aussi les distances (2 octets) des cartes STeaMi qu'il entend
directement. Comme l'original, il n'écoute que R2 : le code passe donc par les deux
relais. L'écran montre les 4 dernières cartes entendues et le courant de la batterie ; la
console série (`mpremote`) suit le scan.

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

NOM_CARTE = 'STeaMi-A'
print('Nom de la carte :', NOM_CARTE)

DUREE_SCAN_MS = 500

cartes = {}  # {nom: (valeur, ticks_ms de la dernière réception)}
presence = None  # dernier code reçu de R2, ou None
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
                    elif donnee and len(donnee) == 1 and nom.startswith('STeaMi-R2'):
                        (presence,) = struct.unpack('b', donnee)
                        cartes[nom] = (presence, ticks_ms())

        await asyncio.sleep_ms(DUREE_SCAN_MS + 50)

        if presence is not None:
            if presence == 0:
                leds.on(Led.RED)
                print('Présence détectée à moins de 300 mm !')
            elif presence == 1:
                leds.on(Led.GREEN)
                print('Présence détectée entre 300 mm et 600 mm !')
            elif presence == 2:
                leds.on(Led.BLUE)
                print('Présence détectée au-delà de 600 mm !')
            await asyncio.sleep_ms(200)
            leds.off()
            presence = None


async def tache_energie():
    global courant
    while True:
        try:
            courant = batterie.current()
        except Exception:
            courant = 0
        await asyncio.sleep(1)


async def tache_affichage():
    while True:
        ecran.clear()
        ecran.text(NOM_CARTE, 'N')

        recentes = sorted(cartes.items(), key=lambda c: c[1][1], reverse=True)[:4]

        # Une hauteur de texte plus une marge entre deux lignes
        y = ecran.u(40)
        pas = ecran.text_height() + ecran.u(2)
        for nom, (valeur, _) in recentes:
            ecran.text(f'{nom[-4:]}: {valeur}', (centrer_x('XXXX: XXX'), y))
            y += pas

        ecran.text(f'I: {courant:.1f} mA', (centrer_x('I: XX.X mA'), y + ecran.u(5)))
        ecran.show()
        await asyncio.sleep(0.3)


async def main():
    await asyncio.gather(tache_ble(), tache_affichage(), tache_energie())


asyncio.run(main())
