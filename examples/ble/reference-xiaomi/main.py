"""Référence BLE : la carte compare sa température et son humidité à celles d'un
thermo-hygromètre Xiaomi LYWSD03MMC posé près d'elle, reçues par BLE.

L'écran montre les deux mesures et leur différence : une photo de la carte suffit pour
contrôler ses capteurs. Une ligne CSV part sur la console série toutes les PERIODE_CSV_S
secondes, pour garder une trace de l'essai :
  t_s;adresse;rssi;format;T_ref;HR_ref;T_carte;HR_carte;HR_ref_a_T_carte
Pour l'enregistrer : `mpremote soft-reset mount . run main.py | tee essai.csv`. Pour arrêter,
fermer le terminal ou appuyer sur RESET : Ctrl-C bloquerait mpremote.

Matériel : radio BLE et écran de la carte, capteurs de température et d'humidité de la
carte, et un Xiaomi LYWSD03MMC avec le micrologiciel pvvx
(https://github.com/pvvx/ATC_MiThermometer), dans l'un de ses formats : « custom » (pvvx),
« atc1441 » ou BTHome v2 non chiffré. Le micrologiciel Xiaomi d'origine chiffre ses
données : le programme le signale mais ne peut pas le lire.

Laisser la carte et le capteur côte à côte une dizaine de minutes avant de comparer : la
carte chauffe en fonctionnant et les deux capteurs ne réagissent pas à la même vitesse.

Écran, de haut en bas :
  Carte       température et humidité mesurées par la carte ;
  nom         température et humidité reçues du Xiaomi ;
  HR à Tc     humidité qu'aurait l'air de référence à la température de la carte (Tc) ;
  Ecart       carte moins référence : température, puis humidité de la carte moins
              « HR à Tc » ;
  en bas      RSSI du capteur et âge de sa dernière trame, en secondes.
« -- » marque une mesure absente.

Choix du capteur : avec CAPTEUR_CIBLE = "", la carte suit le Xiaomi de meilleur RSSI entendu
pendant les OUBLI_S dernières secondes, en pratique celui qui est à côté. Elle le garde
tant qu'un autre n'est pas entendu au moins HYSTERESIS dB plus fort, pour ne pas sauter
entre deux capteurs côte à côte. Renseigner CAPTEUR_CIBLE avec une adresse MAC
("A4:C1:38:...") ou un nom BLE pour en imposer un.

Humidité à la température de la carte : la carte chauffe son propre capteur, qui mesure un
air plus chaud, donc plus sec en humidité relative, que celui de la pièce. À quantité de
vapeur d'eau égale, l'humidité relative baisse quand la température monte (formule de
Magnus). Comparer l'humidité de la carte à « HR à Tc » retire cet effet et ne laisse que
l'erreur du capteur.

Précision attendue (valeurs des fiches techniques) :
  Xiaomi LYWSD03MMC (Sensirion SHTC3 dans la plupart des lots) : +-0,2 C, +-2 % RH
  STeaMi V1c (Bosch BME280) : +-0,5 C (+-1 C sur la plage), +-3 % RH
  STeaMi V1a, V1b (Wurth WSEN-HIDS) : +-0,2 C, +-1,8 % RH
Lors d'un essai de 10 minutes sur une V1c (écran allumé, scan BLE continu), deux Xiaomi
concordaient à 0,15 C et 1 % RH près, et la carte lisait environ 4,3 C au-dessus de l'air :
l'essentiel de la différence de température est l'auto-échauffement. Son humidité était
environ 11 % RH sous celle du Xiaomi, et environ 4 % RH en dessous une fois ramenée à la
température de la carte.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import asyncio
import math
import time

from steami import Humidity, Screen, Temperature
from steami_screen import DARK, GRAY, WHITE
from xiaomi_ble import decode, humidity_at

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

import aioble  # noqa: E402  (après ecran.begin() : le tampon de l'écran est alloué d'un bloc)

CAPTEUR_CIBLE = ''  # "" : le plus proche ; sinon une adresse MAC ou un nom BLE
OUBLI_S = 60  # s : un capteur muet depuis plus longtemps n'est plus choisi (trames par à-coups)
PERIODE_CSV_S = 5  # s
MAX_CAPTEURS = 20  # borne la mémoire quand beaucoup de capteurs sont à portée
HYSTERESIS = 6  # dB : un autre capteur doit être nettement plus fort pour remplacer le suivi

temperature = Temperature()
humidite = Humidity()
temperature.begin()
humidite.begin()

capteurs = {}  # adresse -> {"nom", "rssi", "vu", "m"}
suivi = None  # adresse du capteur affiché
debut = time.ticks_ms()


def maintenant():
    return time.ticks_diff(time.ticks_ms(), debut) // 1000


def noter(adresse, nom, rssi, m):
    if adresse not in capteurs and len(capteurs) >= MAX_CAPTEURS:
        plus_vieux = min(capteurs, key=lambda a: capteurs[a]['vu'])
        del capteurs[plus_vieux]
    nouveau = adresse not in capteurs
    c = capteurs.setdefault(adresse, {'nom': '', 'rssi': rssi, 'vu': 0, 'm': None})
    if nom:
        c['nom'] = nom
    c['rssi'], c['vu'], c['m'] = rssi, maintenant(), m
    if nouveau:
        print('# capteur', adresse, nom or '?', m['format'])


def choisir():
    global suivi
    vivants = [
        a
        for a in capteurs
        if maintenant() - capteurs[a]['vu'] <= OUBLI_S
        and capteurs[a]['m'].get('temperature') is not None
    ]
    if CAPTEUR_CIBLE:
        cible = CAPTEUR_CIBLE.upper()
        for a in vivants:
            if a == cible or capteurs[a]['nom'].upper() == cible:
                return a
        return None
    if not vivants:
        return None
    meilleur = max(vivants, key=lambda a: capteurs[a]['rssi'])
    # Deux capteurs côte à côte ont presque le même RSSI : garder celui qui est suivi
    if suivi not in vivants or capteurs[meilleur]['rssi'] >= capteurs[suivi]['rssi'] + HYSTERESIS:
        suivi = meilleur
    return suivi


async def tache_scan():
    while True:
        # Scan actif : la réponse de scan porte le nom BLE
        async with aioble.scan(1500, interval_us=30000, window_us=30000, active=True) as resultats:
            async for r in resultats:
                m = decode(r.adv_data) or decode(r.resp_data)
                if m is None:
                    continue
                adresse = m.get('mac') or r.device.addr_hex().upper()
                if m['format'] == 'mibeacon':
                    if adresse not in capteurs:
                        print("# micrologiciel Xiaomi d'origine (chiffré, illisible) :", adresse)
                        capteurs[adresse] = {'nom': '', 'rssi': r.rssi, 'vu': maintenant(), 'm': m}
                    continue
                noter(adresse, r.name(), r.rssi, m)
        await asyncio.sleep_ms(100)


def ligne(texte, y, couleur=WHITE):
    # Centré : un caractère avance de 8 px sur les deux écrans
    largeur = len(texte) * 8
    ecran.text(texte, ((ecran.width - largeur) // 2, ecran.u(y)), couleur)


def releve(t, h):
    st = '--.-C' if t is None or math.isnan(t) else f'{t:.1f}C'
    sh = '--%' if h is None or math.isnan(h) else f'{h:.1f}%'
    return st + ' ' + sh


def nombre(v):
    return '' if v is None or math.isnan(v) else f'{v:.2f}'


def ecart(a, b, fmt):
    if a is None or b is None or math.isnan(a) or math.isnan(b):
        return '--'
    return fmt.format(a - b)


async def tache_affichage():
    dernier_csv = -PERIODE_CSV_S
    print('t_s;adresse;rssi;format;T_ref;HR_ref;T_carte;HR_carte;HR_ref_a_T_carte')
    while True:
        t_carte, h_carte = temperature.read(), humidite.read()
        a = choisir()
        ecran.clear()
        ecran.title('Référence BLE')
        ligne('Carte', 38, GRAY)
        ligne(releve(t_carte, h_carte), 47)
        if a is None:
            ligne('Xiaomi ?', 60, GRAY)
            ligne('recherche...', 70, DARK)
        else:
            c = capteurs[a]
            m = c['m']
            t_ref, h_ref = m.get('temperature'), m.get('humidity')
            # La carte chauffe : son humidité se compare à celle de l'air de référence
            # ramené à la température de la carte (Tc)
            h_ramenee = humidity_at(t_ref, h_ref, t_carte)
            ligne(c['nom'] or a[-8:], 58, GRAY)
            ligne(releve(t_ref, h_ref), 67)
            ligne('HR à Tc ' + ('--%' if h_ramenee is None else f'{h_ramenee:.1f}%'), 76, GRAY)
            ligne('Ecart', 87, GRAY)
            ligne(
                ecart(t_carte, t_ref, '{:+.1f}C') + ' ' + ecart(h_carte, h_ramenee, '{:+.1f}%'),
                96,
            )
            ligne('{}dB {}s'.format(c['rssi'], maintenant() - c['vu']), 107, DARK)
            if maintenant() - dernier_csv >= PERIODE_CSV_S:
                dernier_csv = maintenant()
                print(
                    ';'.join(
                        (
                            str(maintenant()),
                            a,
                            str(c['rssi']),
                            m['format'],
                            nombre(t_ref),
                            nombre(h_ref),
                            nombre(t_carte),
                            nombre(h_carte),
                            nombre(h_ramenee),
                        )
                    )
                )
        ecran.show()
        await asyncio.sleep(1)


async def main():
    await asyncio.gather(tache_scan(), tache_affichage())


asyncio.run(main())
