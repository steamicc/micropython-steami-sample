"""Chasse au trésor « chaud / froid » en BLE.

Deux cartes font tourner le même programme. HAUT/BAS (UP/DOWN) choisit TRÉSOR (le
trésor, une balise) ou CHERCHEUR (le chercheur), RIGHT valide (CHERCHEUR est choisi
automatiquement au bout de 10 s) ; LEFT revient au choix à tout moment.

Le chercheur écoute la balise « Beacon_M1 » du trésor, traduit son RSSI en zone de
proximité, l'affiche (jauge, visage) et bipe de plus en plus vite :
  FROID   (  0 à 25 ) visage triste    1 bip lent toutes les 3 s    (440 Hz)
  TIÈDE   ( 25 à 50 ) visage endormi   1 bip toutes les 1,2 s       (660 Hz)
  CHAUD   ( 50 à 75 ) visage content   2 bips toutes les 500 ms     (880 Hz)
  BRÛLANT ( 75 à 100] visage amoureux  3 bips rapides toutes les 150 ms (1200 Hz)
Tant que le trésor n'est pas trouvé, le chercheur montre un visage surpris et bipe
brièvement chaque seconde.

Matériel : 2 cartes STeaMi (n'importe quelle révision), radio BLE, D-PAD, buzzer et écran
de la carte.

Fonctionnement :
  - lissage : une moyenne mobile exponentielle (EMA_ALPHA) réagit vite aux grands sauts de
    RSSI et amortit les petites fluctuations ;
  - hystérésis : la proximité doit dépasser un seuil de ZONE_HYSTERESIS % avant que la
    zone change, pour que l'écran et le son ne papillonnent pas aux frontières ;
  - buzzer : `steami.tone()` joue le son avec un timer matériel et ne bloque pas, donc le
    scan et l'écran continuent pendant un bip ;
  - étalonnage : régler RSSI_MAX (cartes à 1-2 cm) et RSSI_MIN (cartes à environ 5 m) selon
    la pièce ; le chercheur affiche le RSSI lissé sur la console série à chaque changement
    de zone.

Le trésor annonce le nom « Beacon_M1 » seul, en annonce non connectable : la même trame
qu'en Arduino (ble-hot-cold) et que les balises des autres programmes de localisation.

Parcours de localisation BLE : après ble-rssi-proximity (RSSI et moyenne), celui-ci ajoute
lissage, hystérésis et retour sonore. La suite, ble-room-mapper, collecte des mesures dans
plusieurs pièces.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import asyncio
from time import ticks_diff, ticks_ms

from steami import Buttons, Screen, no_tone, tone
from steami_screen import BLUE, RED, YELLOW

NOM_BALISE = 'Beacon_M1'

# begin() en premier : l'image de l'écran demande un gros bloc de RAM.
ecran = Screen()
ecran.begin()

import aioble  # noqa: E402

# === Boutons ===
boutons = Buttons()
boutons.begin()

DPAD = ('UP', 'DOWN', 'LEFT', 'RIGHT')


def lire_bouton():
    """Nom du bouton du D-PAD enfoncé (UP, DOWN, LEFT puis RIGHT), ou None."""
    for nom in DPAD:
        if boutons.is_pressed(nom):
            return nom
    return None


# =============================================================================
# === ÉTALONNAGE ==============================================================
# =============================================================================
# Régler ces deux valeurs selon l'environnement :
#   - cartes à 1-2 cm l'une de l'autre, noter le RSSI -> RSSI_MAX
#   - cartes à environ 5 m, noter le RSSI -> RSSI_MIN
RSSI_MIN = -80  # dBm : loin (froid)
RSSI_MAX = -30  # dBm : tout près (brûlant)

# Poids de l'EMA : 0 = figé, 1 = pas de lissage.
# 0,4 réagit vite aux grands sauts tout en amortissant le bruit.
EMA_ALPHA = 0.4

# =============================================================================
# === PARAMÈTRES BLE ET RYTHME ================================================
# =============================================================================
INTERVALLE_ANNONCE_US = 50_000  # intervalle d'annonce de la balise (50 ms)
DUREE_ANNONCE_MS = 100  # fenêtre courte par appel à advertise()
DUREE_SCAN_MS = 200  # scan court : plus réactif
DELAI_SIGNAL_MS = 3000  # signal perdu après ce délai sans annonce
PERIODE_ECRAN_MS = 150  # rafraîchissement de l'écran (indépendant du scan)

CHOIX_MODE_S = 10  # validation automatique du choix

# =============================================================================
# === ZONES DE PROXIMITÉ ======================================================
# =============================================================================
ZONE_COLD = 25
ZONE_WARM = 50
ZONE_HOT = 75

# Bande morte autour de chaque seuil : il faut la dépasser de ce pourcentage pour changer
# de zone. 8 % absorbent le bruit typique du RSSI BLE (~5 dBm sur 50 dBm, soit 10 %).
ZONE_HYSTERESIS = 8

ZONES = [
    ('FROID', BLUE, 'sad'),
    ('TIÈDE', YELLOW, 'sleeping'),
    ('CHAUD', RED, 'happy'),
    ('BRÛLANT !', RED, 'love'),
]

# Bips par zone : (fréquence Hz, durée d'un bip ms, nombre de bips, écart entre bips ms).
# Les rythmes différents rendent les zones reconnaissables les yeux fermés.
BIPS = [
    (440, 80, 1, 0),  # FROID : un bip grave et lent
    (660, 100, 1, 0),  # TIÈDE : un bip moyen
    (880, 70, 2, 80),  # CHAUD : da-dum  da-dum
    (1200, 55, 3, 50),  # BRÛLANT : rafale de trois bips rapides
]

# Attente APRÈS chaque groupe de bips avant le suivant (ms).
INTERVALLES_ZONE = (3000, 1200, 500, 150)

# =============================================================================
# === ÉTAT PARTAGÉ ============================================================
# =============================================================================
rssi_courant = float(RSSI_MIN)  # RSSI lissé par l'EMA
derniere_balise = 0
balise_vue = False
zone_courante = 0  # 0 = FROID, 1 = TIÈDE, 2 = CHAUD, 3 = BRÛLANT
sortie_demandee = False


# =============================================================================
# === BUZZER ==================================================================
# =============================================================================


async def jouer_bip(frequence, duree_ms):
    """Joue un bip sans bloquer la boucle d'événements."""
    tone(frequence, duree_ms)
    await asyncio.sleep_ms(duree_ms)


async def jouer_motif(zone):
    """Joue le groupe de bips de la zone."""
    frequence, duree, nombre, ecart = BIPS[zone]
    for i in range(nombre):
        await jouer_bip(frequence, duree)
        if ecart and i < nombre - 1:
            await asyncio.sleep_ms(ecart)


async def attendre_ms(ms):
    """Attend ms, mais s'arrête dès la sortie, un changement de zone ou la balise
    trouvée ou perdue."""
    zone = zone_courante
    vue = balise_vue
    ecoule = 0
    while ecoule < ms:
        if sortie_demandee or balise_vue != vue or zone_courante != zone:
            return
        await asyncio.sleep_ms(50)
        ecoule += 50


async def tache_buzzer():
    """Joue les bips qui reflètent la zone de proximité."""
    while not sortie_demandee:
        if not balise_vue:
            # Recherche : un bip court et grave chaque seconde.
            await jouer_bip(350, 50)
            await attendre_ms(1000)
            continue
        zone = zone_courante
        await jouer_motif(zone)
        await attendre_ms(INTERVALLES_ZONE[zone])
    no_tone()


# =============================================================================
# === OUTILS ==================================================================
# =============================================================================


def construire_trame(nom):
    """Trame minimale : le nom complet seul."""
    nom_octets = nom.encode()
    return bytes((len(nom_octets) + 1, 0x09)) + nom_octets


def rssi_vers_proximite(rssi):
    """Ramène le RSSI lissé à une proximité de 0 à 100 %."""
    borne = max(RSSI_MIN, min(RSSI_MAX, rssi))
    return int((borne - RSSI_MIN) / (RSSI_MAX - RSSI_MIN) * 100)


def changer_zone(proximite):
    """Monte ou descend d'une seule zone à la fois, avec l'hystérésis."""
    global zone_courante
    z = zone_courante
    seuils = (ZONE_COLD, ZONE_WARM, ZONE_HOT)
    if z < 3 and proximite >= seuils[z] + ZONE_HYSTERESIS:
        z += 1
    elif z > 0 and proximite < seuils[z - 1] - ZONE_HYSTERESIS:
        z -= 1
    zone_courante = z


async def dormir_interruptible(ms):
    """Dort ms, mais s'arrête dès que la sortie est demandée."""
    while ms > 0 and not sortie_demandee:
        await asyncio.sleep_ms(min(100, ms))
        ms -= 100


# =============================================================================
# === CHOIX DU MODE ===========================================================
# =============================================================================

MODES = ['TRÉSOR', 'CHERCHEUR']


def dessiner_choix(choix, reste):
    ecran.clear()
    ecran.title('CHOIX MODE')
    ecran.menu(MODES, selected=choix)
    ecran.subtitle('H/B:choix', 'D:OK', f'{reste}s')
    ecran.show()


async def choisir_mode():
    """Choix du mode au D-PAD, validé automatiquement au bout de 10 s.

    Vrai pour TRÉSOR.
    """
    global sortie_demandee
    sortie_demandee = False

    choix = 1  # CHERCHEUR par défaut
    precedent = None
    reste = CHOIX_MODE_S

    # Le bouton du mode précédent doit être relâché.
    while lire_bouton() is not None:
        await asyncio.sleep_ms(20)

    while reste > 0:
        dessiner_choix(choix, reste)
        for _ in range(20):  # 20 x 50 ms = 1 s par seconde du compte à rebours
            bouton = lire_bouton()
            if bouton != precedent:
                if bouton == 'UP':
                    choix = 0
                    dessiner_choix(choix, reste)
                elif bouton == 'DOWN':
                    choix = 1
                    dessiner_choix(choix, reste)
                elif bouton == 'RIGHT':
                    dessiner_choix(choix, 0)
                    await asyncio.sleep_ms(300)
                    return choix == 0
            precedent = bouton
            await asyncio.sleep_ms(50)
        reste -= 1

    return choix == 0


# =============================================================================
# === SORTIE PAR LEFT =========================================================
# =============================================================================


async def tache_sortie():
    """Demande la sortie quand LEFT a été appuyé puis relâché, puis s'arrête."""
    global sortie_demandee
    while lire_bouton() is not None:
        await asyncio.sleep_ms(20)
    while True:
        if lire_bouton() == 'LEFT':
            while lire_bouton() is not None:
                await asyncio.sleep_ms(20)
            sortie_demandee = True
            return
        await asyncio.sleep_ms(50)


# =============================================================================
# === MODE TRÉSOR (BALISE) ====================================================
# =============================================================================


async def tache_ble_tresor():
    """Annonce la balise du trésor jusqu'à la sortie."""
    trame = construire_trame(NOM_BALISE)
    print(f'Mode trésor : annonce sous le nom {NOM_BALISE}')
    while not sortie_demandee:
        try:
            await aioble.advertise(
                interval_us=INTERVALLE_ANNONCE_US,
                adv_data=trame,
                connectable=False,
                timeout_ms=DUREE_ANNONCE_MS,
            )
        except asyncio.TimeoutError:
            pass


async def tache_affichage_tresor():
    """Montre le mode trésor à l'écran jusqu'à la sortie."""
    while not sortie_demandee:
        ecran.clear()
        ecran.title('TRÉSOR')
        ecran.face('love', compact=True)
        ecran.subtitle('À trouver !', NOM_BALISE, 'GAUCHE : menu')
        ecran.show()
        await dormir_interruptible(2000)


async def lancer_tresor():
    ecran.clear()
    ecran.title('TRÉSOR')
    ecran.face('love', compact=True)
    ecran.subtitle('Démarrage...')
    ecran.show()
    await asyncio.sleep_ms(800)
    await asyncio.gather(tache_ble_tresor(), tache_affichage_tresor(), tache_sortie())


# =============================================================================
# === MODE CHERCHEUR (SCANNER) ================================================
# =============================================================================


async def tache_ble_chercheur():
    """Écoute la balise du trésor et met l'état partagé à jour, avec l'EMA."""
    global rssi_courant, derniere_balise, balise_vue, zone_courante
    premiere_mesure = True
    while not sortie_demandee:
        async with aioble.scan(
            DUREE_SCAN_MS, interval_us=10000, window_us=10000, active=True
        ) as scanner:
            async for resultat in scanner:
                if sortie_demandee:
                    break
                if resultat.name() != NOM_BALISE:
                    continue
                brut = resultat.rssi
                if premiere_mesure:
                    rssi_courant = float(brut)
                    premiere_mesure = False
                else:
                    rssi_courant = EMA_ALPHA * brut + (1 - EMA_ALPHA) * rssi_courant
                proximite = rssi_vers_proximite(rssi_courant)
                zone_avant = zone_courante
                changer_zone(proximite)
                derniere_balise = ticks_ms()
                balise_vue = True
                if zone_courante != zone_avant:
                    print(
                        f'ema={rssi_courant:.1f} dBm  prox={proximite}%'
                        f'  -> {ZONES[zone_courante][0]}'
                    )

        if sortie_demandee:
            break

        if balise_vue and ticks_diff(ticks_ms(), derniere_balise) > DELAI_SIGNAL_MS:
            balise_vue = False
            premiere_mesure = True
            rssi_courant = float(RSSI_MIN)
            zone_courante = 0
            print('Signal perdu')


async def tache_affichage_chercheur():
    """Rafraîchit l'écran à cadence fixe, d'après l'état partagé."""
    while not sortie_demandee:
        ecran.clear()
        if balise_vue:
            proximite = rssi_vers_proximite(rssi_courant)
            nom, couleur, visage = ZONES[zone_courante]
            ecran.gauge(proximite, min_val=0, max_val=100, color=couleur)
            ecran.title(nom)
            ecran.face(visage, compact=True)
            ecran.subtitle(f'{int(rssi_courant)} dBm', f'{proximite}%')
        else:
            ecran.title('RECHERCHE...')
            ecran.face('surprised', compact=True)
            ecran.subtitle('Écoute de', NOM_BALISE)
        ecran.show()
        await asyncio.sleep_ms(PERIODE_ECRAN_MS)


async def lancer_chercheur():
    global balise_vue, rssi_courant, zone_courante
    balise_vue = False
    rssi_courant = float(RSSI_MIN)
    zone_courante = 0

    ecran.clear()
    ecran.title('CHERCHEUR')
    ecran.face('surprised', compact=True)
    ecran.subtitle('Démarrage...', 'GAUCHE : menu')
    ecran.show()
    await asyncio.sleep_ms(800)
    await asyncio.gather(
        tache_ble_chercheur(), tache_affichage_chercheur(), tache_buzzer(), tache_sortie()
    )


# =============================================================================
# === PROGRAMME PRINCIPAL =====================================================
# =============================================================================


async def main():
    while True:
        if await choisir_mode():
            await lancer_tresor()
        else:
            await lancer_chercheur()


asyncio.run(main())
