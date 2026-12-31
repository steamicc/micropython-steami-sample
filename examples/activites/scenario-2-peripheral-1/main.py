"""Activité « Scénario 2 : capteur » (STeaMi-S).

Réseau de 4 cartes sans connexion : le capteur STeaMi-S annonce une distance, deux relais la transforment en commande puis la font suivre, l'actionneur STeaMi-A allume une LED.
Les autres cartes : scenario-2-relay-1, scenario-2-relay-2 et scenario-2-peripheral-2, chacune dans son dossier. Il faut 4 cartes pour essayer le scénario 2.

Ce capteur mesure la distance chaque seconde et l'annonce en BLE sans connexion possible :
son nom, puis la distance en mm dans les données fabricant (int16 petit-boutiste, sans
identifiant de fabricant). Chaque annonce dure 1 s, puis la carte se tait 200 ms. L'écran
montre le nom, la distance (-1 quand le capteur ne voit rien) et le courant de la
batterie ; la console série (`mpremote`) suit les annonces.

Matériel : capteur de distance VL53L1X, jauge de batterie BQ27441, radio BLE et écran de
la carte.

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

from steami import Battery, Distance, Screen

ecran = Screen()
ecran.begin()  # en premier : l'image prend beaucoup de mémoire
batterie = Battery()
capteur = Distance()

import aioble  # noqa: E402  (après ecran.begin() : le tampon de l'écran est alloué d'un bloc)
import bluetooth  # noqa: E402

ble = bluetooth.BLE()
ble.active(True)

NOM_CARTE = 'STeaMi-S'
print('Nom de la carte :', NOM_CARTE)

DUREE_ANNONCE_MS = 1000  # durée d'une annonce

distance_locale = 0  # en mm
courant = 0  # courant moyen de la batterie, en mA


def trame_annonce(nom, donnee):
    """Trame d'annonce : le nom complet (0x09), puis la donnée constructeur (0xFF)."""
    nom_octets = nom.encode()
    trame = bytearray(bytes((len(nom_octets) + 1, 0x09)) + nom_octets)
    trame += bytes((len(donnee) + 1, 0xFF)) + donnee
    return trame


def centrer_x(gabarit):
    """x qui centre un texte de la longueur de gabarit (8 px par caractère)."""
    return max((ecran.width - len(gabarit) * 8) // 2, 0)


async def tache_ble():
    while True:
        print('Tâche BLE : annonce en cours...')
        trame = trame_annonce(NOM_CARTE, struct.pack('h', distance_locale))
        try:
            await aioble.advertise(
                interval_us=150_000, adv_data=trame, connectable=False, timeout_ms=DUREE_ANNONCE_MS
            )
            print('Annonce terminée.')
        except asyncio.TimeoutError:
            print('Annonce expirée (non connectable).')
        await asyncio.sleep_ms(200)


async def tache_capteur():
    global distance_locale
    while True:
        distance_locale = capteur.read()
        await asyncio.sleep(1)


async def tache_energie():
    global courant
    while True:
        try:
            courant = batterie.current()
        except Exception:
            courant = 0
        await asyncio.sleep(1)


async def tache_affichage():
    # Trois lignes centrées sur l'écran, séparées d'une hauteur de texte plus une marge
    y = ecran.u(50)
    pas = ecran.text_height() + ecran.u(2)
    while True:
        ecran.clear()
        ecran.text(NOM_CARTE, (centrer_x(NOM_CARTE), y))
        ecran.text(f'Moi : {distance_locale}', (centrer_x('Moi : XXX'), y + pas))
        ecran.text(f'I: {courant:.1f} mA', (centrer_x('I: XX.X mA'), y + 2 * pas))
        ecran.show()
        await asyncio.sleep(0.3)


async def main():
    await asyncio.gather(tache_capteur(), tache_ble(), tache_energie(), tache_affichage())


asyncio.run(main())
