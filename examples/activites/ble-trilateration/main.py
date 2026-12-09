"""Positionnement en intérieur par trilatération BLE.

3 cartes balises fixes diffusent leur nom, et une carte mobile mesure la force du signal
(RSSI) de chacune, la convertit en distance, calcule sa position 2D par trilatération et
la dessine comme un point sur un plan de la salle. Toutes les cartes font tourner le même
programme. UP/DOWN parcourt le menu, RIGHT valide.
  - BALISE : choisir Beacon_M1, M2 ou M3, puis poser la carte à la position donnée par
    POSITION_BALISES ; LEFT revient au menu.
  - MOBILE : se déplacer ; l'écran montre les balises (carrés), la position estimée
    (point) et les distances en bas ; LEFT revient au menu.

Matériel : 4 cartes STeaMi (3 balises et 1 mobile), radio BLE, D-PAD et écran (carte
mobile).

Les balises annoncent le nom seul, en annonce non connectable : la même trame qu'en
Arduino (ble-trilateration), donc des balises MicroPython servent une carte mobile
Arduino, et l'inverse.

Chaîne de traitement :
  1. moyenne du RSSI sur les RSSI_SAMPLES derniers paquets de chaque balise ; une balise
     muette depuis 3 s est ignorée ;
  2. distance par le modèle d'affaiblissement logarithmique
     d = 10 ^ ((RSSI_ref - RSSI) / (10 * n)), limitée à DIST_MAX_CM ;
       RSSI_ref : RSSI mesuré à 1 m ;
       n : exposant d'affaiblissement, tiré des RSSI à 1 m et à 2 m :
           n = (RSSI_ref - RSSI_2m) / (10 * log10(2)), soit environ (RSSI_1m - RSSI_2m) / 3 ;
  3. trilatération : résolution des deux équations linéaires obtenues en soustrayant les
     équations des cercles ; un résultat trop loin du centre du triangle est rejeté ;
  4. lissage exponentiel de la position (ALPHA) ;
  5. bande morte : le point ne bouge que si la position lissée s'éloigne de plus de
     DEPLACEMENT_MIN_CM de la position affichée.

Étalonnage pour votre salle : les valeurs du programme viennent de la salle où l'exemple a
été écrit et sont à mesurer de nouveau.
  1. Mesurer la position des balises en centimètres et renseigner POSITION_BALISES,
     ESPACE_L et ESPACE_H.
  2. Poser la carte mobile à 1 m, puis à 2 m de chaque balise : le mode mobile écrit chaque
     seconde sur la console série (`mpremote`) le RSSI moyen de chaque balise.
  3. Renseigner RSSI_REF avec le RSSI à 1 m et EXPOSANT_N avec n.
Mesurer avec la carte STeaMi mobile elle-même : un autre récepteur, comme un téléphone, ne
donne pas le même RSSI.
  Balise   RSSI à 1 m   RSSI à 2 m   n
  M1       -75          -87          3,99
  M2       -75          -88          4,32
  M3       -80          -88          2,66
Positions des balises (cm, mesurées sur place) : M1 = (0, 0), M2 = (420, 0),
M3 = (330, 278).

À observer : près d'une balise la position est précise, au milieu du triangle elle erre de
quelques dizaines de centimètres ; une personne entre la carte mobile et une balise écarte
le point de cette balise ; avec ALPHA proche de 1 le point saute, proche de 0 il traîne.

Parcours de localisation BLE : dernière étape, après ble-room-mapper, dont les mesures aident
à étalonner ce programme.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import asyncio
import math
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen
from steami_screen import DARK, GRAY, LIGHT, WHITE

# begin() en premier : l'image de l'écran demande un gros bloc de RAM.
ecran = Screen()
ecran.begin()
# Écran rond de 128 px (V1a, V1b) : des textes plus courts, pour tenir dans le cercle.
PETIT_ECRAN = ecran.width < 240

import aioble  # noqa: E402

# === Noms des balises ===
NOMS_BALISES = ['Beacon_M1', 'Beacon_M2', 'Beacon_M3']

# === Positions des balises en cm (mesurées sur place) ===
POSITION_BALISES = {
    'Beacon_M1': (0, 0),
    'Beacon_M2': (420, 0),
    'Beacon_M3': (330, 278),
}

# === Centre du triangle (cm) ===
CENTRE = (
    sum(x for x, _ in POSITION_BALISES.values()) // len(POSITION_BALISES),
    sum(y for _, y in POSITION_BALISES.values()) // len(POSITION_BALISES),
)

# Une balise muette depuis ce délai est ignorée.
RSSI_MAX_AGE_MS = 3000

# === Étalonnage de l'affaiblissement (mesuré sur place) ===
# RSSI_REF : RSSI à 1 mètre
RSSI_REF = {
    'Beacon_M1': -75,
    'Beacon_M2': -75,
    'Beacon_M3': -80,
}

# Exposant d'affaiblissement n, tiré des mesures à 1 m et à 2 m :
#   n = (RSSI_ref - RSSI_2m) / (10 * log10(2))
EXPOSANT_N = {
    'Beacon_M1': 3.99,
    'Beacon_M2': 4.32,
    'Beacon_M3': 2.66,
}

# === Limite des distances ===
DIST_MAX_CM = 430  # un peu plus que la plus grande distance réelle (420 cm de M1 à M2)

# === Validité de la trilatération ===
DIST_VALIDE_MAX_CM = 550  # solution rejetée si elle est plus loin du centre

# === Lissage du RSSI ===
RSSI_SAMPLES = 8

# === Filtrage de la position ===
ALPHA = 0.15  # lissage exponentiel : 0 = maximal, 1 = aucun
DEPLACEMENT_MIN_CM = 15  # déplacement affiché ignoré en dessous

# === Boutons ===
boutons = Buttons()
boutons.begin()

# === Paramètres BLE ===
INTERVALLE_ANNONCE_US = 50_000
DUREE_ANNONCE_MS = 100
DUREE_SCAN_MS = 300

# === État partagé ===
rssi_courant = {}
position_estimee = None
position_filtree = None
arret = False
historique_rssi = {nom: [] for nom in NOMS_BALISES}

# === Zone du plan à l'écran (pixels) ===
# Définie en unités de 128 px, ramenées à la taille réelle de l'écran par ecran.u().
PLAN_X = ecran.u(28)
PLAN_Y = ecran.u(14)
PLAN_L = ecran.u(72)
PLAN_H = ecran.u(72)

# === Espace réel représenté (cm) ===
ESPACE_L = 450
ESPACE_H = 310


# =============================================================================
# === OUTILS ==================================================================
# =============================================================================


def construire_trame(nom):
    """Trame minimale : le nom complet seul."""
    nom_octets = nom.encode()
    return bytearray(bytes((len(nom_octets) + 1, 0x09)) + nom_octets)


def attendre_relache(bouton):
    """Attend que le bouton soit relâché."""
    while boutons.is_pressed(bouton):
        sleep_ms(20)


async def attendre_relache_async(bouton):
    """Attend que le bouton soit relâché, en laissant tourner les autres tâches."""
    while boutons.is_pressed(bouton):
        await asyncio.sleep_ms(20)


def rssi_recents():
    """{nom de balise: rssi} pour les balises entendues récemment."""
    maintenant = ticks_ms()
    return {
        nom: rssi
        for nom, (rssi, vu_a) in rssi_courant.items()
        if ticks_diff(maintenant, vu_a) < RSSI_MAX_AGE_MS
    }


def choisir(titre, elements):
    """Menu au D-PAD : renvoie l'indice choisi."""
    choix = 0
    while True:
        ecran.clear()
        ecran.title(titre)
        ecran.menu(elements, selected=choix)
        if PETIT_ECRAN:
            ecran.subtitle('H/B : choix', 'D : OK')
        else:
            ecran.subtitle('HAUT/BAS : choix', 'DROITE : OK')
        ecran.show()

        sleep_ms(150)
        if boutons.is_pressed('UP'):
            attendre_relache('UP')
            choix = (choix - 1) % len(elements)
        elif boutons.is_pressed('DOWN'):
            attendre_relache('DOWN')
            choix = (choix + 1) % len(elements)
        elif boutons.is_pressed('RIGHT'):
            attendre_relache('RIGHT')
            return choix


def rssi_vers_distance(rssi, nom_balise):
    """Convertit le RSSI en distance (cm) par le modèle propre à chaque balise.

    La distance est limitée à DIST_MAX_CM pour éviter les valeurs aberrantes.
    """
    ref = RSSI_REF.get(nom_balise, -75)
    n = EXPOSANT_N.get(nom_balise, 3.5)
    d_m = 10 ** ((ref - rssi) / (10 * n))
    return min(d_m * 100, DIST_MAX_CM)


def lisser_rssi(nom, nouveau_rssi):
    """Moyenne glissante des mesures de RSSI."""
    historique = historique_rssi[nom]
    historique.append(nouveau_rssi)
    if len(historique) > RSSI_SAMPLES:
        historique.pop(0)
    return sum(historique) // len(historique)


def trilaterer(distances):
    """Estime la position 2D à partir des distances aux 3 balises.

    Rejette les solutions trop loin du centre du triangle.

    distances : dict {nom de balise: distance en cm}
    Renvoie (x, y) en cm, ou None si invalide.
    """
    if len(distances) < 3:
        return None

    noms = list(distances.keys())
    x1, y1 = POSITION_BALISES[noms[0]]
    x2, y2 = POSITION_BALISES[noms[1]]
    x3, y3 = POSITION_BALISES[noms[2]]
    r1 = distances[noms[0]]
    r2 = distances[noms[1]]
    r3 = distances[noms[2]]

    a = 2 * (x2 - x1)
    b = 2 * (y2 - y1)
    c = r1**2 - r2**2 - x1**2 + x2**2 - y1**2 + y2**2
    d = 2 * (x3 - x1)
    e = 2 * (y3 - y1)
    f = r1**2 - r3**2 - x1**2 + x3**2 - y1**2 + y3**2

    denominateur = a * e - b * d
    if abs(denominateur) < 1e-6:
        return None

    x = (c * e - f * b) / denominateur
    y = (a * f - d * c) / denominateur

    # Rejet si trop loin du centre
    dx = x - CENTRE[0]
    dy = y - CENTRE[1]
    if math.sqrt(dx * dx + dy * dy) > DIST_VALIDE_MAX_CM:
        return None

    return (x, y)


def filtrer_position(nouvelle):
    """Lisse la position, puis ignore les déplacements inférieurs à DEPLACEMENT_MIN_CM.

    La moyenne mobile exponentielle (position_filtree) est mise à jour à chaque nouvelle
    position. La bande morte ne s'applique qu'à la position affichée (position_estimee) :
    un déplacement lent mais régulier s'additionne jusqu'à dépasser DEPLACEMENT_MIN_CM,
    puis le point suit.
    """
    global position_filtree

    if position_filtree is None:
        position_filtree = nouvelle
        return position_filtree

    position_filtree = (
        ALPHA * nouvelle[0] + (1 - ALPHA) * position_filtree[0],
        ALPHA * nouvelle[1] + (1 - ALPHA) * position_filtree[1],
    )

    if position_estimee is not None:
        dx = position_filtree[0] - position_estimee[0]
        dy = position_filtree[1] - position_estimee[1]
        if math.sqrt(dx * dx + dy * dy) < DEPLACEMENT_MIN_CM:
            return position_estimee

    return position_filtree


def monde_vers_ecran(x, y):
    """Convertit des coordonnées réelles (cm) en pixels du plan."""
    px = PLAN_X + int(x / ESPACE_L * PLAN_L)
    py = PLAN_Y + PLAN_H - int(y / ESPACE_H * PLAN_H)
    px = max(PLAN_X, min(PLAN_X + PLAN_L, px))
    py = max(PLAN_Y, min(PLAN_Y + PLAN_H, py))
    return px, py


# =============================================================================
# === MODE BALISE =============================================================
# =============================================================================


async def tache_ble_balise(nom_balise):
    """Annonce Beacon_Mx jusqu'à l'arrêt."""
    trame = construire_trame(nom_balise)
    print(f'Mode balise : annonce sous le nom {nom_balise}')
    while not arret:
        try:
            await aioble.advertise(
                interval_us=INTERVALLE_ANNONCE_US,
                adv_data=trame,
                connectable=False,
                timeout_ms=DUREE_ANNONCE_MS,
            )
        except asyncio.TimeoutError:
            pass


async def tache_affichage_balise(nom_balise):
    """Montre l'état de la balise à l'écran jusqu'à l'arrêt."""
    while not arret:
        ecran.clear()
        ecran.title('BALISE')
        ecran.subtitle(nom_balise, 'En émission', 'GAUCHE : menu')
        ecran.show()
        await asyncio.sleep_ms(1000)


async def tache_bouton_balise():
    """Attend LEFT pour quitter le mode balise."""
    global arret
    while not arret:
        if boutons.is_pressed('LEFT'):
            await attendre_relache_async('LEFT')
            arret = True
            return
        await asyncio.sleep_ms(100)


async def lancer_balise(nom_balise):
    """Mode balise, jusqu'à l'appui sur LEFT."""
    await asyncio.gather(
        tache_ble_balise(nom_balise),
        tache_affichage_balise(nom_balise),
        tache_bouton_balise(),
    )


# =============================================================================
# === MODE MOBILE =============================================================
# =============================================================================


async def tache_ble_mobile():
    """Écoute toutes les balises et met à jour le RSSI lissé."""
    while not arret:
        async with aioble.scan(
            DUREE_SCAN_MS, interval_us=10000, window_us=10000, active=True
        ) as scanner:
            async for resultat in scanner:
                nom = resultat.name()
                if nom in NOMS_BALISES:
                    rssi_courant[nom] = (lisser_rssi(nom, resultat.rssi), ticks_ms())


async def tache_affichage_mobile():
    """Calcule la trilatération, filtre la position et dessine le plan."""
    global position_estimee, arret

    nombre_tours = 0

    while not arret:
        if boutons.is_pressed('LEFT'):
            await attendre_relache_async('LEFT')
            arret = True
            break

        # RSSI moyen des balises entendues récemment. Écrit chaque seconde sur la console
        # série, pour mesurer RSSI_REF et EXPOSANT_N.
        rssi = rssi_recents()
        nombre_tours += 1
        if nombre_tours % 5 == 0:
            print('RSSI:', rssi)

        # Distances d'après le RSSI lissé
        distances = {
            nom: rssi_vers_distance(rssi[nom], nom) for nom in NOMS_BALISES if nom in rssi
        }

        # Trilatération et filtrage
        if len(distances) == 3:
            position_brute = trilaterer(distances)
            if position_brute:
                position_estimee = filtrer_position(position_brute)

        # Dessin du plan
        ecran.clear()
        ecran.rect(PLAN_X, PLAN_Y, PLAN_L, PLAN_H, DARK)

        # Balises, avec leur étiquette
        for nom, (cx, cy) in POSITION_BALISES.items():
            px, py = monde_vers_ecran(cx, cy)
            demi = ecran.u(3)
            ecran.rect(px - demi, py - demi, 2 * demi, 2 * demi, LIGHT, fill=True)
            court = nom[-2:]
            # Étiquette centrée sur le repère, au-dessus (en dessous près du bord haut)
            lx = px - ecran.text_width(court) // 2
            ecart = demi + ecran.u(3)
            if py > PLAN_Y + ecran.u(20):
                ly = py - ecart - ecran.text_height()
            else:
                ly = py + ecart
            ecran.text(court, (lx, ly), GRAY)

        # Position filtrée
        if position_estimee:
            ex = max(0, min(ESPACE_L, position_estimee[0]))
            ey = max(0, min(ESPACE_H, position_estimee[1]))
            px, py = monde_vers_ecran(ex, ey)
            ecran.circle(px, py, ecran.u(3), WHITE, fill=True)

        # Distances en bas
        if distances:
            morceaux = [
                f'{nom[-2:]}:{int(distances[nom])}cm' for nom in NOMS_BALISES if nom in distances
            ]
            ecran.subtitle(*morceaux)
        else:
            ecran.subtitle('Recherche...', 'GAUCHE : menu')

        ecran.show()
        await asyncio.sleep_ms(200)


async def lancer_mobile():
    """Mode mobile, jusqu'à l'appui sur LEFT."""
    await asyncio.gather(tache_ble_mobile(), tache_affichage_mobile())


# =============================================================================
# === PROGRAMME PRINCIPAL =====================================================
# =============================================================================

while True:
    rssi_courant = {}
    position_estimee = None
    position_filtree = None
    arret = False
    historique_rssi = {nom: [] for nom in NOMS_BALISES}

    if choisir('CHOIX MODE', ['MOBILE', 'BALISE']) == 1:
        nom_balise = NOMS_BALISES[choisir('CHOIX BALISE', NOMS_BALISES)]

        ecran.clear()
        ecran.title('BALISE')
        ecran.subtitle(nom_balise, 'Démarrage...')
        ecran.show()
        sleep_ms(500)

        asyncio.run(lancer_balise(nom_balise))

        ecran.clear()
        ecran.title('ARRÊTÉ')
        ecran.subtitle('Retour au menu')
        ecran.show()
        sleep_ms(1000)

    else:
        ecran.clear()
        ecran.title('TRILATÉRATION')
        ecran.subtitle('Recherche...', 'GAUCHE : menu')
        ecran.show()
        sleep_ms(500)

        asyncio.run(lancer_mobile())

        ecran.clear()
        ecran.title('ARRÊTÉ')
        ecran.subtitle('Retour au menu')
        ecran.show()
        sleep_ms(1000)
