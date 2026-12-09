"""Détecteur de proximité BLE.

Deux cartes font tourner le même programme. Pendant le compte à rebours de 10 s du
démarrage, tenir le bouton UP du D-PAD fait de la carte la balise « Beacon_M1 ». Sinon
elle devient le scanner, qui moyenne le RSSI de la balise (2 mesures) et l'affiche en
jauge de proximité de 0 à 100 %.

Matériel : 2 cartes STeaMi (n'importe quelle révision), radio BLE, bouton UP du D-PAD et
écran de la carte.

La balise annonce le nom seul, en annonce non connectable : la même trame qu'en Arduino
(ble-rssi-proximity), donc une balise MicroPython et un scanner Arduino se comprennent,
et l'inverse. Beacon_M1 est aussi la première balise de ble-hot-cold, ble-room-mapper et
ble-trilateration : une carte laissée en mode balise sert à tous ces programmes.

Fonctionnement :
  - le scanner garde les annonces nommées Beacon_M1 et moyenne les RSSI_SAMPLES dernières
    valeurs de RSSI pour réduire le bruit ;
  - la moyenne est ramenée linéairement de RSSI_MIN (-90 dBm, loin) à RSSI_MAX (-30 dBm,
    contre la balise) sur 0 à 100 % ;
  - la jauge devient rouge au-dessus de 70 %.

À observer : éloigner les cartes fait baisser la jauge, mais pas linéairement avec la
distance (le RSSI est logarithmique) ; une main ou un corps entre les cartes fait baisser
le RSSI sans changer la distance ; augmenter RSSI_SAMPLES stabilise l'affichage mais le
rend plus lent.

Parcours de localisation BLE : deuxième étape, après ble-beacon (trame d'une balise).
La suivante, ble-hot-cold, lisse la mesure et ajoute un retour sonore.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import asyncio
from time import sleep_ms

from steami import Buttons, Screen
from steami_screen import GRAY, LIGHT, RED

# begin() en premier : l'image de l'écran demande un gros bloc de RAM.
ecran = Screen()
ecran.begin()

import aioble  # noqa: E402

# Même nom que la première balise de ble-hot-cold, ble-room-mapper et ble-trilateration :
# une seule carte balise sert à tous.
NOM_BALISE = 'Beacon_M1'

# === Boutons ===
boutons = Buttons()
boutons.begin()

# === Paramètres BLE ===
INTERVALLE_ANNONCE_US = 50_000  # une annonce toutes les 50 ms : détection rapide
DUREE_ANNONCE_MS = 100  # fenêtre d'annonce courte
DUREE_SCAN_MS = 500  # scans très courts : réaction rapide
RSSI_SAMPLES = 2  # peu de mesures : réaction rapide
RSSI_MIN = -90  # dBm : loin
RSSI_MAX = -30  # dBm : tout près

# === Fenêtre de choix du mode ===
CHOIX_MODE_S = 10

# === État partagé ===
mesures_rssi = []
rssi_courant = RSSI_MIN


def construire_trame(nom):
    """Trame minimale : le nom complet seul."""
    nom_octets = nom.encode()
    return bytearray(bytes((len(nom_octets) + 1, 0x09)) + nom_octets)


def rssi_vers_proximite(rssi):
    """Ramène le RSSI à une proximité de 0 à 100 %."""
    borne = max(RSSI_MIN, min(RSSI_MAX, rssi))
    return int((borne - RSSI_MIN) / (RSSI_MAX - RSSI_MIN) * 100)


def couleur_proximite(proximite):
    """Couleur de la jauge selon la proximité."""
    if proximite > 70:
        return RED
    if proximite > 40:
        return LIGHT
    return GRAY


def choisir_mode():
    """Compte à rebours de 10 s : UP tenu à la fin d'une seconde choisit la balise."""
    print('Tenir le bouton HAUT pour le mode BALISE, le relâcher pour le mode SCANNER.')
    for reste in range(CHOIX_MODE_S, 0, -1):
        ecran.clear()
        ecran.title('CHOIX MODE')
        ecran.subtitle('HAUT : BALISE', 'sinon : SCANNER', f'{reste}s...')
        ecran.show()
        sleep_ms(1000)
        if boutons.is_pressed('UP'):
            print('Bouton HAUT tenu -> mode BALISE')
            return True
    print('Bouton HAUT relâché -> mode SCANNER')
    return False


# =============================================================================
# === MODE BALISE =============================================================
# =============================================================================


async def tache_ble_balise():
    """Annonce NOM_BALISE sans arrêt."""
    trame = construire_trame(NOM_BALISE)
    print(f'Mode balise : annonce sous le nom {NOM_BALISE}')
    while True:
        try:
            await aioble.advertise(
                interval_us=INTERVALLE_ANNONCE_US,
                adv_data=trame,
                connectable=False,
                timeout_ms=DUREE_ANNONCE_MS,
            )
        except asyncio.TimeoutError:
            pass


async def tache_affichage_balise():
    """Montre l'état de la balise à l'écran."""
    while True:
        ecran.clear()
        ecran.title('BALISE')
        ecran.subtitle(NOM_BALISE, 'En émission')
        ecran.show()
        await asyncio.sleep_ms(1000)


async def lancer_balise():
    await asyncio.gather(tache_ble_balise(), tache_affichage_balise())


# =============================================================================
# === MODE SCANNER ============================================================
# =============================================================================


def moyenne_rssi(rssi):
    """Ajoute une mesure et renvoie la moyenne des RSSI_SAMPLES dernières."""
    mesures_rssi.append(rssi)
    if len(mesures_rssi) > RSSI_SAMPLES:
        mesures_rssi.pop(0)
    return sum(mesures_rssi) // len(mesures_rssi)


async def tache_ble_scanner():
    global rssi_courant
    compteur_affichage = 0
    while True:
        async with aioble.scan(
            DUREE_SCAN_MS, interval_us=10000, window_us=10000, active=True
        ) as scanner:
            async for resultat in scanner:
                if resultat.name() == NOM_BALISE:
                    rssi_courant = moyenne_rssi(resultat.rssi)
                    print(f'RSSI : {resultat.rssi} dBm, moyenne : {rssi_courant} dBm')
                    compteur_affichage += 1
                    # L'écran est redessiné toutes les 3 réceptions de la balise.
                    if compteur_affichage >= 3:
                        compteur_affichage = 0
                        proximite = rssi_vers_proximite(rssi_courant)
                        ecran.clear()
                        ecran.title('PROXIMITÉ')
                        ecran.gauge(
                            proximite, min_val=0, max_val=100, color=couleur_proximite(proximite)
                        )
                        ecran.value(str(rssi_courant), unit='dBm')
                        ecran.subtitle(f'{proximite}%')
                        ecran.show()


# =============================================================================
# === POINT D'ENTRÉE ==========================================================
# =============================================================================

est_balise = choisir_mode()

ecran.clear()
ecran.title('MODE BALISE' if est_balise else 'MODE SCANNER')
ecran.subtitle('Démarrage...')
ecran.show()
sleep_ms(1000)
asyncio.run(lancer_balise() if est_balise else tache_ble_scanner())
