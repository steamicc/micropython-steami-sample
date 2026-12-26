"""ExAO : suivre le CO2 d'une salle avec un capteur Qwiic, et mesurer l'effet d'une fenêtre ouverte.

D'après les fiches Mesurer la qualité de l'air en classe (projet SteamCity) et Mesurer la qualité de l'air
selon le nombre d'élèves (projet The Dexter Lab), Wiki@LAB, CC BY-SA 4.0.

« Combien de temps faut-il pour renouveler l'air de la classe ? » Chaque personne qui respire ajoute du
CO2 à l'air de la salle ; l'air du dehors en contient peu. Le programme écrit une ligne par minute : le
CO2 baisse dès que l'air se renouvelle. **Usage pédagogique seulement** : ni contrôle de la qualité de
l'air, ni comparaison à un seuil réglementaire.

**Ce programme n'a pas encore été essayé avec un vrai capteur** : il suit la documentation du capteur.

Matériel : une STeaMi V1c et un module SCD41 (ou SCD40) à connecteur Qwiic / STEMMA QT, branché par son
câble sur J3 ou J4, au dos de la carte (bus externe, `I2C('I2CEXT')`). Une V1a ou une V1b demande un câble
adaptateur JST PH vers JST SH. Pour un relevé de plus d'une heure, alimenter la carte par un chargeur USB.

Démarrage : l'écran montre le CO2, en ppm, puis la température et l'humidité. La première mesure demande
5 secondes (« En chauffe »). **Attendre une dizaine de minutes**, le temps que le capteur prenne la
température de la salle, puis appuyer sur A : le relevé démarre, avec une ligne tout de suite, puis une
par minute (PERIODE_S). Un nouvel appui sur A met en pause, un autre reprend ; le temps continue pendant
la pause.

**Noter sur papier** chaque ouverture et chaque fermeture de fenêtre, les entrées et les sorties, avec la
durée affichée par la carte à ce moment. Le fichier n'a pas de colonne pour cela, et B ne sert qu'à
effacer, au démarrage.

L'air du dehors sert de repère. Poser la carte et le capteur dehors, à l'ombre, à l'abri du vent et loin
des personnes et des voitures, attendre une dizaine de minutes, puis noter la valeur. Au besoin, écrire
dans CORRECTION_PPM ce qu'il faut ajouter à la mesure pour retrouver la valeur attendue dehors (430 ppm
environ fin 2026 loin des villes, davantage près d'une rue) : si l'écran affiche 470, écrire -40. Le
programme ne règle rien dans le capteur. Il y coupe l'étalonnage automatique jusqu'à la prochaine coupure
de courant : ce réglage prend l'air le moins chargé de la semaine pour de l'air du dehors, et pourrait
décaler la courbe au milieu d'un relevé.

Fichier du disque USB, CO2.CSV, et console série : `temps_s;reprise;co2_ppm;temperature_c;humidite_pct`.
`temps_s` compte les secondes depuis le premier appui sur A, pauses comprises ; `reprise` vaut 0, puis 1
de plus à chaque redémarrage. Noter l'heure du départ. Après une coupure de courant, le relevé reprend
seul au bout de 30 secondes, et la durée de la coupure n'est pas comptée : noter aussi l'heure de la
reprise. A pendant ces 30 secondes arrête la reprise.

L'écran signale : « Pas de capteur » (module absent ou débranché), « En chauffe » (première mesure
attendue), « Capteur muet » (plus de mesure depuis 15 secondes). Dans ces trois cas, les cases de la ligne
restent vides, et le programme cherche le capteur toutes les 5 secondes : rebranché, il est repris tout
seul. « 2 en attente » : lignes refusées par le disque, que le programme essaie de nouveau d'écrire ;
« 1 perdue » : ligne qui ne sera jamais écrite ; « Sans fichier » : rien ne s'enregistre jusqu'au
redémarrage, les mesures sont seulement sur la console.

Durée : le fichier est limité à 16 000 octets, soit environ 11 heures à une ligne par minute. Plein, il
arrête le relevé et l'écran affiche « Fichier plein ». Pour repartir d'un fichier vide, tenir B pendant le
démarrage jusqu'au message « Effacement ». La puce de la carte ne garde qu'un seul fichier, partagé avec
les autres programmes : si un autre fichier est là, l'écran le dit (B l'efface, A continue sans fichier).

Pour copier le fichier : appuyer sur A (pause), attendre que l'écran n'indique plus de ligne en attente,
puis débrancher le câble USB, et aussi la batterie si elle est branchée, et rebrancher à l'ordinateur (le
bouton Reset ne suffit pas). Le fichier est sur le lecteur STEAMI. Appuyer sur A pendant les 30 secondes
pour que le relevé ne reprenne pas.

Exactitude. Le capteur suit un changement avec retard : 63 % au bout d'une minute environ. Pour un SCD41,
le fabricant annonce ±(50 ppm + 2,5 %) jusqu'à 1 000 ppm, ±(50 ppm + 3 %) jusqu'à 2 000 ppm. Le CO2 lu
dépend de la pression de l'air : au branchement, le programme donne au capteur celle du baromètre de la
carte. La température et l'humidité viennent du module, avec sa correction d'usine : elles sont
indicatives.

Bibliothèque : `scd4x`, qui n'est pas dans le firmware ; sans elle, l'écran affiche « scd4x absente ».
L'installer une fois sur la carte, et de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/scd4x`.

Firmware STeaMi MicroPython v0.86.1 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Pour un relevé sans ordinateur, copier le programme
sur la carte (`mpremote cp main.py releve.py suivi.py :`) : il démarre alors avec elle, et reprend
seul après une coupure.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from machine import I2C
from steami import Pressure, Screen

ecran = Screen()
ecran.begin()

from suivi import LongRecorder  # noqa: E402

try:
    from scd4x import SCD4X
    from scd4x.exceptions import SCD4XNotFound
except ImportError:
    ecran.clear()
    ecran.title('CO2')
    ecran.value('--')
    ecran.subtitle('Bibliothèque', 'scd4x absente')
    ecran.show()
    raise

PERIODE_S = 60  # une ligne par minute
CORRECTION_PPM = 0  # ajoutée au CO2 : à régler dehors, voir plus haut
LECTURE_MS = 1000  # le capteur a une nouvelle mesure toutes les 5 secondes
ESSAI_MS = 5000  # entre deux recherches d'un capteur absent
MUET_MS = 15000  # sans mesure depuis ce temps : capteur muet
PAUSE_MS = 20
NAN = float('nan')
RIEN = (NAN, NAN, NAN)

barometre = Pressure()
capteur = None
panne = None  # texte affiché à la place de la température et de l'humidité
mesures = RIEN  # CO2 (ppm), température (°C), humidité (%)
recue = 0  # instant de la dernière mesure, ou du branchement
lecture = 0


def brancher():
    """Cherche le capteur et démarre ses mesures. Lève OSError s'il ne répond pas."""
    trouve = SCD4X(I2C('I2CEXT'))
    trouve.set_auto_calibration(False)  # jusqu'à la prochaine coupure de courant
    trouve.set_continuous()
    pression = barometre.read()
    if 700 <= pression <= 1200:  # faux aussi pour nan
        trouve.set_ambient_pressure_hpa(pression)
    return trouve


def lire():
    """Lit une nouvelle mesure s'il y en a une ; cherche le capteur s'il manque."""
    global capteur, panne, mesures, recue, lecture
    lecture = ticks_ms()
    try:
        if capteur is None:
            capteur = brancher()
            recue = ticks_ms()
            panne = 'En chauffe'
        elif capteur.data_ready():
            co2, temperature, humidite = capteur.read()
            mesures = (co2 + CORRECTION_PPM, temperature, humidite)
            recue = ticks_ms()
            panne = None
    except OSError as erreur:
        if capteur is None:
            panne = 'Pas de capteur' if isinstance(erreur, SCD4XNotFound) else 'Capteur muet'
        # Sinon, une lecture manquée : la mesure précédente vaut encore quelques secondes.
    if capteur is not None and ticks_diff(ticks_ms(), recue) >= MUET_MS:
        capteur = None  # à chercher de nouveau
        mesures = RIEN
        panne = 'Capteur muet'


def lecture_due():
    attente = ESSAI_MS if capteur is None else LECTURE_MS
    return ticks_diff(ticks_ms(), lecture) >= attente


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
    return 'CO2'


def details():
    """Les deux lignes du bas (14 caractères au plus)."""
    mesure = panne or f'{mesures[1]:.1f} °C {mesures[2]:.0f} %'
    if suivi.resume_in:
        return panne or 'A : attendre', f'Reprise : {suivi.resume_in} s'
    if suivi.running:
        return mesure, duree(suivi.time_s)
    return mesure, 'A : reprendre' if suivi.time_s else 'A : démarrer'


def afficher():
    """Redessine l'écran, seulement si quelque chose a changé."""
    global page
    valeur = '--' if panne else f'{mesures[0]:.0f}'
    nouvelle = (titre(), valeur, details())
    if nouvelle == page:
        return
    page = nouvelle
    ecran.clear()
    ecran.title(nouvelle[0])
    if panne:
        ecran.value(valeur)
    else:
        ecran.value(valeur, unit='ppm')
    ecran.subtitle(*nouvelle[2])
    ecran.show()


suivi = LongRecorder('CO2', 'co2_ppm;temperature_c;humidite_pct', ecran, PERIODE_S)
page = None
lire()

while True:
    a_ecrire = suivi.update()
    if suivi.full:
        sleep_ms(PAUSE_MS)
        continue  # ne rien dessiner : l'écran garde « Fichier plein »
    if a_ecrire or lecture_due():
        lire()
    if a_ecrire:
        suivi.record(f'{mesures[0]:.0f}', f'{mesures[1]:.1f}', f'{mesures[2]:.1f}')
        page = None  # `record()` a pu afficher un message
        if suivi.full:
            continue
    afficher()
    sleep_ms(PAUSE_MS)
