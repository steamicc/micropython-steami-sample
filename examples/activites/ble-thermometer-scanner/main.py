"""Activité « Relevé de thermo-hygromètres Xiaomi en BLE ».

La carte écoute les thermo-hygromètres Xiaomi LYWSD03MMC à portée, jusqu'à MAX_CAPTEURS
capteurs et MAX_MESURES mesures chacun. Pour le capteur choisi, l'écran montre la courbe
d'une grandeur, son minimum et son maximum, la dernière valeur et le temps écoulé depuis
le démarrage. A change de capteur, B change de grandeur : température, humidité, tension
de la pile, pile en %.

Matériel : radio BLE, boutons A et B et écran de la carte, et au moins un Xiaomi
LYWSD03MMC (toutes les versions matérielles) avec le micrologiciel pvvx
(https://github.com/pvvx/ATC_MiThermometer), dans l'un de ses formats : « custom » (pvvx),
« atc1441 » ou BTHome v2 non chiffré. Le micrologiciel Xiaomi d'origine chiffre ses
données : il est ignoré. Pour installer le micrologiciel pvvx et donner un nom à chaque
capteur : https://pvvx.github.io/ATC_MiThermometer (outil TelinkMiFlasher). L'écran montre
le nom BLE de chaque capteur, ou la fin de son adresse.

Le module xiaomi_ble décode la donnée de service (type d'annonce 0x16) de la trame plutôt
que des octets à des positions fixes : les trois formats sont reconnus. Mettre dans
CAPTEURS_SUIVIS une liste de noms BLE (par exemple ["chambre", "salon"]) pour ne suivre
que ces capteurs.

La console série (`mpremote mount . run main.py`) affiche chaque mesure reçue.

Même programme que la version Arduino, avec une correction commune : un appui tenu sur A
ou B ne fait plus défiler toutes les 100 ms (un appui = un pas), et l'heure de chaque
mesure, jamais affichée, n'est plus gardée.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import asyncio
from time import ticks_diff, ticks_ms

from steami import Buttons, Screen
from steami_screen import DARK, WHITE
from xiaomi_ble import decode

ecran = Screen()
ecran.begin()  # en premier : l'image prend beaucoup de mémoire
boutons = Buttons()
boutons.begin()

import aioble  # noqa: E402  (après ecran.begin() : le tampon de l'écran est alloué d'un bloc)

# Paramètres du scan
DUREE_SCAN_MS = 250
INTERVALLE_SCAN_US = 30000
FENETRE_SCAN_US = 30000
PAUSE_SCAN_S = 0.1

MAX_MESURES = 100  # mesures gardées par capteur
MAX_CAPTEURS = 8  # capteurs gardés en mémoire

GRANDEURS = ["temperature", "humidity", "batteryLevel", "batteryPercentage"]
# Noms BLE des capteurs à suivre ; vide : tous les thermomètres lisibles
CAPTEURS_SUIVIS = []

mesures = {}  # adresse -> liste de relevés
noms_capteurs = {}  # adresse -> nom BLE
nb_capteurs = 0
index_capteur = 0
index_grandeur = 0


def garder(adresse, m):
    """Garde un relevé décodé par xiaomi_ble.decode()."""
    if adresse not in mesures:
        if len(mesures) >= MAX_CAPTEURS:
            return
        mesures[adresse] = []

    mesures[adresse].append(
        {
            "temperature": m["temperature"],
            "humidity": m["humidity"],
            "batteryLevel": m["voltage"],  # en volts
            "batteryPercentage": m["battery"],  # en %
        }
    )

    if len(mesures[adresse]) > MAX_MESURES:
        mesures[adresse].pop(0)

    print(
        "-> {}: {} C, {} %, battery {} %".format(
            noms_capteurs.get(adresse, adresse), m["temperature"], m["humidity"], m["battery"]
        )
    )


async def tache_scan():
    """Écoute les annonces et garde les mesures des capteurs lisibles."""
    print("---Starting Scan---")
    while True:
        async with aioble.scan(
            DUREE_SCAN_MS, interval_us=INTERVALLE_SCAN_US, window_us=FENETRE_SCAN_US, active=True
        ) as scanner:
            async for resultat in scanner:
                # La donnée de service des formats pvvx est dans l'annonce ; le nom BLE
                # peut n'arriver que dans la réponse de scan.
                m = decode(resultat.adv_data) or decode(resultat.resp_data)
                if m is None or m["format"] == "mibeacon":
                    continue
                adresse = m["mac"] or resultat.device.addr_hex().upper()
                nom = resultat.name()
                if nom:
                    noms_capteurs[adresse] = nom
                if CAPTEURS_SUIVIS and noms_capteurs.get(adresse) not in CAPTEURS_SUIVIS:
                    continue
                garder(adresse, m)
        await asyncio.sleep(PAUSE_SCAN_S)


def centrer_x(texte):
    """x qui centre un texte (8 px par caractère, sur 128 px comme sur 240 px)."""
    return (ecran.width - len(texte) * 8) // 2


async def tache_affichage():
    global nb_capteurs
    debut = ticks_ms()
    u = ecran.u
    k = ecran.k

    while True:
        ecran.clear()

        if not mesures:
            ecran.text("Scanning ...", "CENTER")
            ecran.show()
            await asyncio.sleep(2)
            continue

        # Rang du capteur choisi
        nb_capteurs = len(mesures)
        ecran.text(f"{index_capteur + 1}/{nb_capteurs}", "N")

        # Nom du capteur choisi
        adresse = list(mesures.keys())[index_capteur]
        nom = noms_capteurs.get(adresse, adresse[-8:])
        ecran.text(nom, (centrer_x(nom), u(30)))
        ecran.line(0, u(41), ecran.width - 1, u(41), DARK)

        # Mesures de la grandeur choisie, sans les relevés absents (None)
        grandeur = GRANDEURS[index_grandeur]
        valeurs = [r[grandeur] for r in mesures[adresse] if r[grandeur] is not None]
        maxi = max(valeurs) if valeurs else 0
        mini = min(valeurs) if valeurs else 0

        # Courbe (entre y = u(46) et y = u(74), x dans le cercle)
        courbe_x = u(6)
        courbe_l = u(122) - courbe_x
        courbe_bas = u(74)
        courbe_h = u(28)
        if maxi != mini and len(valeurs) > 1:
            n = len(valeurs)
            for i in range(1, n):
                x1 = courbe_x + int((i - 1) * courbe_l / (n - 1))
                y1 = courbe_bas - int((valeurs[i - 1] - mini) / (maxi - mini) * courbe_h)
                x2 = courbe_x + int(i * courbe_l / (n - 1))
                y2 = courbe_bas - int((valeurs[i] - mini) / (maxi - mini) * courbe_h)
                for d in range(k):  # trait de k px
                    ecran.line(x1, y1 + d, x2, y2 + d, WHITE)
        else:
            # Ligne horizontale s'il n'y a pas de variation
            ecran.line(courbe_x, u(60), courbe_x + courbe_l, u(60), WHITE)

        # Minimum et maximum
        ecran.line(0, u(78), ecran.width - 1, u(78), DARK)
        for fmt in ("{:.2f}", "{:.1f}", "{:.0f}"):  # moins de décimales si trop large
            texte_min = fmt.format(mini) + " <"
            texte_max = "> " + fmt.format(maxi)
            if (len(texte_min) + len(texte_max)) * 8 + 4 <= ecran.width - 2 * u(6):
                break
        hauteur_ligne = ecran.text_height() + u(2)  # une ligne + marge
        y = u(78) + u(2)
        ecran.text(texte_min, (u(6), y))
        ecran.text(texte_max, (ecran.width - u(6) - len(texte_max) * 8, y))
        y += hauteur_ligne

        # Dernière valeur reçue
        if valeurs:
            if grandeur == "temperature":
                unite = "C"
            elif grandeur == "batteryLevel":
                unite = "V"
            else:
                unite = "%"
            derniere = f"{grandeur[0].upper()}: {valeurs[-1]:.2f}{unite}"
            ecran.text(derniere, (centrer_x(derniere), y))

        # Temps écoulé depuis le démarrage
        y += hauteur_ligne - u(1)
        ecran.line(0, y, ecran.width - 1, y, DARK)
        ecran.text(f"{ticks_diff(ticks_ms(), debut) // 1000}s", "S")

        ecran.show()
        await asyncio.sleep(1)


async def tache_boutons():
    """A : capteur suivant ; B : grandeur suivante. Un appui = un pas."""
    global index_capteur, index_grandeur
    while True:
        if boutons.was_pressed("A") and nb_capteurs > 0:
            index_capteur = (index_capteur + 1) % nb_capteurs
        if boutons.was_pressed("B"):
            index_grandeur = (index_grandeur + 1) % len(GRANDEURS)
        await asyncio.sleep(0.1)


async def main():
    await asyncio.gather(tache_scan(), tache_affichage(), tache_boutons())


asyncio.run(main())
