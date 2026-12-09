"""Relevé du RSSI dans une salle.

Une carte scanner et 2 ou 3 cartes balises, toutes avec le même programme. UP/DOWN
parcourt le menu, RIGHT valide.
  - BALISE : choisir Beacon_M1, M2 ou M3, puis la carte l'annonce ; LEFT revient au menu.
    Placer les balises en triangle autour de la salle.
  - SCANNER : la carte affiche le RSSI de chaque balise (--- si elle n'est plus entendue
    depuis 3 s). On se déplace dans la salle, RIGHT enregistre un point, LEFT arrête. Les
    mesures vont dans le fichier RSSI_MAP.CSV de la clé USB de la carte (DAPLink), lisible
    depuis l'ordinateur, au format :
        point_id,beacon_name,rssi
        1,Beacon_M1,-62
        1,Beacon_M2,-71
        1,Beacon_M3,-80
        2,Beacon_M1,-58
    Une balise muette depuis RSSI_MAX_AGE_MS (3 s) est affichée « --- » et n'est pas
    enregistrée.

Matériel : 3 ou 4 cartes STeaMi (2 ou 3 balises et 1 scanner), radio BLE, D-PAD, écran, et
mémoire flash du DAPLink sur la carte scanner.

Entrer dans le mode SCANNER efface le fichier précédent. Quand la flash contient déjà un
fichier, le programme demande avant de l'effacer (CONSERVER ou EFFACER) : copier
RSSI_MAP.CSV depuis la clé USB de la carte avant de commencer un nouveau relevé.

Les balises annoncent le nom seul, en annonce non connectable : la même trame qu'en
Arduino (ble-room-mapper), donc des balises MicroPython servent un scanner Arduino, et
l'inverse.

Étalonnage : deux cartes à la même distance ne donnent pas toujours le même RSSI. Coller le
scanner contre chaque balise à tour de rôle et renseigner RSSI_OFFSET pour que les trois
balises donnent la même valeur.

À observer : enregistrer plusieurs points au même endroit (le RSSI varie de plusieurs dB
d'une mesure à l'autre) ; comparer avec une personne entre le scanner et une balise.

Parcours de localisation BLE : après ble-hot-cold, c'est l'étape de collecte de données
(empreinte radio). Les mesures servent à étalonner la suite, ble-trilateration.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import asyncio
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen, Steami, UsbFile
from steami_screen import LIGHT

# begin() en premier : l'image de l'écran demande un gros bloc de RAM.
ecran = Screen()
ecran.begin()
# Écran rond de 128 px (V1a, V1b) : des textes plus courts, pour tenir dans le cercle.
PETIT_ECRAN = ecran.width < 240

import aioble  # noqa: E402

# === Noms des balises ===
NOMS_BALISES = ['Beacon_M1', 'Beacon_M2', 'Beacon_M3']

# === Décalages d'étalonnage du RSSI (dB, propres à vos cartes) ===
# Deux cartes à la même distance ne donnent pas toujours le même RSSI. Pour comparer les
# balises, coller le scanner contre chacune à tour de rôle, noter le RSSI affiché et
# ajouter le décalage qui les ramène à la même valeur.
DECALAGE_RSSI = {
    'Beacon_M1': 0,
    'Beacon_M2': 0,
    'Beacon_M3': 0,
}

# Une balise muette depuis ce délai est affichée « --- » et n'est pas enregistrée.
RSSI_MAX_AGE_MS = 3000

# === Boutons ===
boutons = Buttons()
boutons.begin()

# === Fichier de la clé USB (flash du DAPLink) ===
fichier = UsbFile()

# === Paramètres BLE ===
INTERVALLE_ANNONCE_US = 50_000
DUREE_ANNONCE_MS = 100
DUREE_SCAN_MS = 500

# === État partagé ===
rssi_courant = {}
numero_point = 0
arret = False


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
# === MODE SCANNER ============================================================
# =============================================================================


async def tache_ble_scanner():
    """Écoute toutes les balises et note leur RSSI, décalage compris."""
    while not arret:
        async with aioble.scan(
            DUREE_SCAN_MS, interval_us=10000, window_us=10000, active=True
        ) as scanner:
            async for resultat in scanner:
                nom = resultat.name()
                if nom in NOMS_BALISES:
                    rssi = resultat.rssi + DECALAGE_RSSI.get(nom, 0)
                    rssi_courant[nom] = (rssi, ticks_ms())


async def tache_affichage_scanner():
    """Affiche le RSSI des balises, enregistre les points et gère l'arrêt."""
    global numero_point, arret

    while not arret:
        if boutons.is_pressed('RIGHT'):
            await attendre_relache_async('RIGHT')
            mesures = rssi_recents()
            if mesures:
                numero_point += 1
                for nom, rssi in mesures.items():
                    ligne = f'{numero_point},{nom},{rssi}'
                    fichier.write_line(ligne)
                    print(ligne)

                ecran.clear()
                ecran.title(f'Point {numero_point} OK')
                ecran.subtitle(f'{len(mesures)} balises', 'DROITE : suite', 'GAUCHE : arrêt')
                ecran.show()
                await asyncio.sleep_ms(800)

        elif boutons.is_pressed('LEFT'):
            await attendre_relache_async('LEFT')
            arret = True
            break

        else:
            ecran.clear()
            ecran.title('RELEVÉ RSSI')

            mesures = rssi_recents()
            y = ecran.u(40)
            hauteur_ligne = ecran.text_height() + ecran.u(6)  # une ligne + l'espace
            for nom in NOMS_BALISES:
                rssi = mesures.get(nom, '---')
                libelle = f'{nom[-2:]}: {rssi} dBm'
                x = (ecran.width - ecran.text_width(libelle)) // 2
                ecran.text(libelle, (x, y), LIGHT)
                y += hauteur_ligne

            ecran.subtitle(f'#{numero_point}', 'D:noter G:fin')
            ecran.show()

        await asyncio.sleep_ms(200)


async def lancer_scanner():
    """Mode scanner, jusqu'à l'arrêt."""
    await asyncio.gather(tache_ble_scanner(), tache_affichage_scanner())


# =============================================================================
# === PROGRAMME PRINCIPAL =====================================================
# =============================================================================


def flash_non_vide():
    """Vrai quand la flash contient déjà un fichier.

    Une flash effacée se lit 0xFF : tout autre contenu est un fichier (un relevé
    précédent ou un autre fichier) que la nouvelle session détruirait.
    """
    flash = Steami.daplink_flash()
    return flash is not None and flash.read(1) not in (b'', b'\xff')


while True:
    # Remise à zéro de l'état
    rssi_courant = {}
    numero_point = 0
    arret = False

    # Menu du mode
    if choisir('CHOIX MODE', ['SCANNER', 'BALISE']) == 1:
        # Mode balise : choix de l'identifiant
        nom_balise = NOMS_BALISES[choisir('CHOIX BALISE', NOMS_BALISES)]

        ecran.clear()
        ecran.title('BALISE')
        ecran.subtitle(nom_balise, 'Démarrage...')
        ecran.show()
        sleep_ms(500)

        asyncio.run(lancer_balise(nom_balise))

        # Retour au menu après LEFT
        ecran.clear()
        ecran.title('ARRÊTÉ')
        ecran.subtitle('Retour au menu')
        ecran.show()
        sleep_ms(1000)

    else:
        # Mode scanner : l'entrée efface le relevé précédent, après confirmation
        if flash_non_vide() and choisir('FLASH NON VIDE', ['CONSERVER', 'EFFACER']) == 0:
            continue
        fichier.set_name('RSSI_MAP', 'CSV')
        fichier.clear()
        fichier.write_line('point_id,beacon_name,rssi')

        ecran.clear()
        ecran.title('RELEVÉ RSSI')
        ecran.subtitle('DROITE : noter', 'GAUCHE : arrêt')
        ecran.show()
        sleep_ms(500)

        asyncio.run(lancer_scanner())

        # Résumé, puis retour au menu
        ecran.clear()
        ecran.title('ENREGISTRÉ !')
        ecran.subtitle(f'{numero_point} points', 'RSSI_MAP.CSV', 'DROITE : menu')
        ecran.show()

        while not boutons.is_pressed('RIGHT'):
            sleep_ms(100)
        attendre_relache('RIGHT')
