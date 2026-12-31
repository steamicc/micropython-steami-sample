"""ExAO : suivre la température et l'humidité d'une pièce pendant plusieurs heures.

D'après la fiche Étudier l'isolation des murs et les îlots de fraîcheur du projet SteamCity (Wiki@LAB), CC BY-SA 4.0.

Pour comparer une pièce aérée et une pièce non aérée : une carte par pièce, avec ce même programme,
posée à 1,5 m du sol et à 1 m au moins des radiateurs et des fenêtres. Au démarrage, l'écran montre
la température et l'humidité de l'air. **Attendre que la température affichée ne change plus (une
dizaine de minutes)**, puis appuyer sur A : le relevé démarre, avec une mesure tout de suite, puis une
toutes les 10 minutes (PERIODE_S). Un nouvel appui sur A met le relevé en pause, un autre le reprend ;
le temps continue pendant la pause.

Tant que la carte n'est pas chaude, les mesures sont fausses : la température est trop basse (jusqu'à
5 °C environ) et l'humidité trop haute. Après une coupure de courant, le relevé reprend avant que la
carte soit chaude : dans l'exploitation, écarter les deux premières lignes de chaque reprise (la
colonne `reprise` augmente de 1).

Température : la carte chauffe, et son capteur indique plus que l'air. Le programme retire ECART_C.
4,7 °C est un ordre de grandeur mesuré sur V1c : l'écart se règle **carte par carte**, avec un
thermomètre posé à côté, sans la toucher :

1. laisser le programme tourner jusqu'à ce que la température affichée ne change plus ;
2. faire la différence : température affichée moins température du thermomètre ;
3. ajouter cette différence (négative si la carte affiche moins) à ECART_C.

Si la carte garde un étalonnage de température dans sa zone de configuration, ce programme ne
l'utilise pas (et ne l'efface pas) : ECART_C est la seule correction, pour la température et pour
l'humidité.

Humidité : l'air réchauffé par la carte paraît plus sec. Le programme recalcule l'humidité relative à
la température de l'air (formule de Magnus) ; elle dépend donc aussi du réglage d'ECART_C. Avant de
comparer deux pièces, laisser les cartes côte à côte et noter la différence entre leurs mesures.

Chaque mesure est écrite dans le fichier du disque USB de la carte, CONFORT.CSV, et sur la console
série : `temps_s;reprise;temperature_c;humidite_pct`. `temps_s` compte les secondes depuis le premier
appui sur A, pauses comprises ; `reprise` vaut 0, puis 1 de plus à chaque redémarrage. Noter l'heure du
départ. Après une coupure de courant, le relevé reprend seul au bout de 30 secondes, et la durée de la
coupure n'est pas comptée : noter aussi l'heure de la reprise. A pendant ces 30 secondes arrête la
reprise.

La puce de la carte ne garde qu'un seul fichier, partagé avec les autres programmes : si un autre
fichier est là, l'écran le dit (B l'efface, A continue sans fichier). Pendant un relevé, la carte ne
sert donc à rien d'autre. Pour repartir d'un fichier vide, tenir le bouton B pendant le démarrage
jusqu'au message « Effacement ». Le fichier est limité à 16 000 octets : environ cinq jours à
une mesure toutes les 10 minutes. Quand il est plein, l'écran affiche « Fichier plein » et le relevé
s'arrête : copier le fichier, puis l'effacer avec B au démarrage.

Pour copier le fichier : appuyer sur A (pause), attendre que l'écran n'indique plus de ligne en
attente, puis débrancher le câble USB, et aussi la batterie si elle est branchée, et rebrancher à
l'ordinateur (le bouton Reset ne suffit pas). Le fichier est sur le lecteur STEAMI. Appuyer sur A
pendant les 30 secondes pour que le relevé ne reprenne pas.

L'écran signale aussi : « Capteur muet » (la case reste vide dans le fichier ; si le message est là dès
le démarrage, redémarrer la carte ; sur V1a et V1b, voir aussi « Bibliothèque » plus bas), « 2 en
attente » (lignes refusées par le disque, que le programme essaie de nouveau d'écrire), « 1 perdue »
(ligne qui ne sera jamais écrite), « Sans fichier » (rien ne s'enregistre jusqu'au redémarrage, les
mesures sont seulement sur la console).

Matériel : la carte seule (capteurs de température et d'humidité, écran, boutons A et B, disque USB),
sur toutes les révisions ; l'écart de 4,7 °C n'a été mesuré que sur V1c. Alimenter la carte par un
chargeur USB.

Bibliothèque, sur V1a et V1b seulement : à partir de la v0.80.0, le firmware ne contient plus
`wsen_hids`, le pilote de leur capteur. Sans lui, l'écran affiche toujours « Capteur muet ».
L'installer une fois sur la carte, et de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/wsen-hids`.

Firmware STeaMi MicroPython v0.86.1 ou plus récent : avec une version plus ancienne, effacer un fichier
presque plein avec B peut bloquer la carte (plus aucun capteur ne répond).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Pour un relevé sans ordinateur,
copier le programme sur la carte (`mpremote cp main.py releve.py suivi.py :`) : il démarre alors
avec elle, et reprend seul après une coupure.
"""

from math import exp
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Chip, Humidity, Screen, Steami, Temperature

ecran = Screen()
ecran.begin()

from suivi import LongRecorder  # noqa: E402

PERIODE_S = 600  # une mesure écrite toutes les 10 minutes
# Ce que la carte indique de plus que l'air, en °C : à régler carte par carte avec un thermomètre.
ECART_C = 4.7
AFFICHAGE_MS = 2000
PAUSE_MS = 20

thermometre = Temperature()
hygrometre = Humidity()


def retirer_etalonnage():
    """Remet le capteur sans correction : celle de la zone de configuration s'ajouterait à ECART_C."""
    if not thermometre.begin():
        return
    puce = thermometre.chip()
    if puce == Chip.BME280:
        capteur = Steami.bme280()
    elif puce == Chip.WSEN_HIDS:
        capteur = Steami.wsen_hids()
    else:
        capteur = Steami.wsen_pads()
    capteur.set_temp_offset(0.0)  # gain 1 aussi ; la zone de configuration n'est pas modifiée


def humidite_corrigee(humidite, lue_c, air_c):
    """L'humidité relative à la température de l'air, pour une humidité lue à lue_c (Magnus)."""
    corrigee = humidite * exp(
        17.625 * lue_c / (243.04 + lue_c) - 17.625 * air_c / (243.04 + air_c)
    )
    return 100.0 if corrigee > 100 else corrigee  # nan reste nan


def lire():
    """La température de l'air et son humidité ; nan pour ce que le capteur ne donne pas."""
    lue_c = thermometre.read()
    air_c = lue_c - ECART_C
    return air_c, humidite_corrigee(hygrometre.read(), lue_c, air_c)


def duree(secondes):
    minutes = secondes // 60
    if minutes < 60:
        return f'{minutes} min'
    return f'{minutes // 60} h {minutes % 60:02d} min'


def titre():
    """Le titre signale ce qui empêche d'écrire."""
    if not suivi.ready:
        return 'Sans fichier'
    if suivi.waiting:
        return f'{suivi.waiting} en attente'
    if suivi.lost:
        return f'{suivi.lost} perdue{"s" if suivi.lost > 1 else ""}'
    return 'Confort'


def details(temperature, humidite):
    """Les deux lignes du bas (14 caractères au plus)."""
    if temperature != temperature or humidite != humidite:  # nan
        mesure = 'Capteur muet'
    else:
        mesure = f'Humidité {humidite:.0f} %'
    if suivi.resume_in:
        if mesure != 'Capteur muet':
            mesure = 'A : attendre'
        return mesure, f'Reprise : {suivi.resume_in} s'
    if suivi.running:
        return mesure, duree(suivi.time_s)
    return mesure, 'A : reprendre' if suivi.time_s else 'A : démarrer'


def afficher(temperature, humidite):
    """Redessine l'écran, seulement si quelque chose a changé."""
    global page
    valeur = '--' if temperature != temperature else f'{temperature:.1f}'
    nouvelle = (titre(), valeur, details(temperature, humidite))
    if nouvelle == page:
        return
    page = nouvelle
    ecran.clear()
    ecran.title(nouvelle[0])
    if valeur == '--':
        ecran.value(valeur)
    else:
        ecran.value(valeur, unit='°C')
    ecran.subtitle(*nouvelle[2])
    ecran.show()


suivi = LongRecorder('CONFORT', 'temperature_c;humidite_pct', ecran, PERIODE_S)
page = None
retirer_etalonnage()
temperature, humidite = lire()
lecture = ticks_ms()

while True:
    a_ecrire = suivi.update()
    if suivi.full:
        sleep_ms(PAUSE_MS)
        continue  # ne rien dessiner : l'écran garde « Fichier plein »
    if a_ecrire or ticks_diff(ticks_ms(), lecture) >= AFFICHAGE_MS:
        temperature, humidite = lire()
        lecture = ticks_ms()
    if a_ecrire:
        suivi.record(f'{temperature:.1f}', f'{humidite:.1f}')
        page = None  # `record()` a pu afficher un message
        if suivi.full:
            continue
    afficher(temperature, humidite)
    sleep_ms(PAUSE_MS)
