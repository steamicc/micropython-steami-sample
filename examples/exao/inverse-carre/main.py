"""ExAO : mesurer comment la lumière reçue diminue quand on s'éloigne d'une lampe.

Activité nouvelle, qui prolonge la fiche Étudier l'énergie de la lumière du projet The Dexter Lab (Wiki@LAB), CC BY-SA 4.0.

Un module Solar Sensor regarde la lampe, et le capteur de distance de la carte mesure à combien elle
se trouve. Si la lumière est divisée par 4 quand la distance double (loi en carré inverse), le produit
lumière × distance² est le même à chaque point.

Montage, dans une pièce sombre :
- un carton clair, vertical, dans le plan du filament ou de la LED de la lampe, qui touche son bord.
  Le capteur de distance vise ce carton, jamais la lampe ;
- la carte debout, face au carton, et le module Solar Sensor à côté d'elle, dans le même plan, face à
  la lampe et à sa hauteur. Fixer les deux sur un même support, à déplacer en ligne droite ;
- le capteur de distance voit un cône, large d'environ la moitié de la distance (calcul) : prendre si
  possible un carton de cette largeur. Rien ne doit entrer dans le cône avant lui : la table peut
  donner une distance trop courte, sans refus. Surélever le tout du quart de la plus grande distance ;
- murs clairs loin de la lampe, table couverte de sombre ;
- vérifier une distance à la règle, du module au centre de l'ampoule (ou à la LED). Si l'écran donne
  2 cm de trop peu, mettre `DECALAGE_MM = 20`.

Déroulé :
1. Lampe éteinte, B mesure la lumière de fond : celle de la pièce et de l'écran de la carte.
2. Allumer la lampe, et attendre une lumière stable.
3. Placer le support : l'écran donne la distance et la lumière. A enregistre un point. Retirer la main :
   la mesure commence après 2 secondes et en dure environ 4. A l'arrête.
4. Recommencer à d'autres distances. Refaire le fond, lampe éteinte, si la lumière de la pièce change.

Un point est la moyenne de 20 lectures. L'écran montre la lumière corrigée (reçue moins fond), la
distance et le produit ; la console, l'écart-type. Un point refusé n'est ni écrit ni compté :
- « Capteur saturé » : une lecture atteint SATURATION, valeur provisoire. Éloigner le support. Si des
  points proches donnent tous la même lumière, le module sature plus bas : baisser ce réglage ;
- « Lumière varie », « Distance varie » : lectures trop dispersées (réglages ECART_LUMIERE et ECART_MM).
  Lampe instable ou qui scintille sur le secteur, ombre qui passe, support qui bouge ;
- « Carton non vu » : carton absent, trop petit ou trop loin (le capteur voit ici jusqu'à environ
  1,3 m). Si le message reste, redémarrer la carte ;
- « Solar absent » : module débranché ;
- « Trop sombre » : la lampe n'ajoute rien de net au fond. Elle est éteinte ou trop loin ;
- « Fond à mesurer » : faire d'abord l'étape 1, à refaire après chaque démarrage.
Un fond refusé laisse en service le précédent. Un fond pris par erreur lampe allumée n'est pas toujours
refusé et fausse les points : vérifier sa valeur à l'écran.

Ce que dit la mesure : le pourcentage est une fraction de la plus grande valeur du module, pas un
éclairement en lux. On ne sait pas si cette valeur double quand la lumière double. Un produit qui
change peut donc venir du module, mais aussi :
- de la lampe : la loi vaut pour une petite source, pas près d'une lampe large ou à réflecteur ;
- de la pièce : murs, table et carton renvoient la lumière de la lampe. Le fond pris lampe éteinte ne
  la retire pas, et le produit monte de loin. Pour la retirer, à chaque distance : lampe allumée, un
  petit cache entre elle et le module, B, puis enlever le cache et A.

Chaque point est écrit sur la console série et dans le fichier du disque USB de la carte, CARRE.CSV :
`point;distance_cm;lumiere_pct;fond_pct;corrigee_pct;produit`. La carte n'a qu'un fichier, partagé
avec les autres programmes : si un autre est là, l'écran le dit (B l'efface, A continue sans fichier).
Après un redémarrage, les points s'ajoutent après une ligne vide et repartent de 1. Pour vider le
fichier, tenir B au démarrage jusqu'à « Effacement ». Pour le voir sur le lecteur STEAMI, débrancher
l'USB et la batterie, puis rebrancher (Reset ne suffit pas). Il contient au moins 400 points ;
ensuite, « fichier plein » : le copier, puis le vider. « sans fichier » : pas de disque, ou écriture
refusée (nouvel essai au point suivant).

Matériel : un module Solar Sensor du Climate Action Kit de Forward Education, branché sur le
connecteur Jacdac de la carte (ne pas y brancher la Breakout Board du kit), une lampe et un carton.

Bibliothèque : `jacdac`, version v0.89.2 ou plus récente, qui n'est pas dans le firmware.
L'installer une fois sur la carte, et de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.89.2 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from math import sqrt
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Distance, Screen

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

from jacdac import SolarSensor  # noqa: E402
from releve import Recorder  # noqa: E402

DECALAGE_MM = 0  # à ajouter à la distance
LECTURES = 20  # par point
ECART_LUMIERE = 5  # écart-type accepté, en % de la lumière moyenne
ECART_PLANCHER = 0.3  # et toujours accepté, en points de %
ECART_MM = 10  # écart-type accepté pour la distance
SATURATION = 99  # en % ; valeur provisoire

ATTENTE_MS = 2000  # le temps de retirer la main
LECTURE_MS = 203  # entre lectures (200 : piégé par une lampe à 100 Hz)
MANQUES_MAX = 5  # lectures manquées acceptées
RESULTAT_MS = 6000  # durée d'affichage d'un résultat
AFFICHAGE_MS = 500
PAUSE_MS = 20


def moyenne_et_ecart(valeurs):
    """La moyenne et l'écart-type."""
    n = len(valeurs)
    moyenne = sum(valeurs) / n
    return moyenne, sqrt(sum((v - moyenne) ** 2 for v in valeurs) / n)


def refus_lumiere(lumieres, moyenne, ecart):
    """La raison de refuser ces lectures, ou None."""
    if max(lumieres) >= SATURATION:
        return 'Capteur saturé'
    if ecart > max(ECART_PLANCHER, moyenne * ECART_LUMIERE / 100):
        return 'Lumière varie'
    return None


def calculer(lumiere, fond, mm):
    """Les colonnes de distance_cm à produit, calculées sur les valeurs arrondies qui sont écrites."""
    lumiere, fond, mm = round(100 * lumiere), round(100 * fond), round(mm)
    corrigee = lumiere - fond
    produit = (corrigee * mm * mm + 5000) // 10000  # en entiers : aucun chiffre perdu
    lumiere, fond, corrigee = ['{:.2f}'.format(v / 100) for v in (lumiere, fond, corrigee)]
    return '{:.1f}'.format(mm / 10), lumiere, fond, corrigee, produit


def afficher(valeur, *details):
    """Redessine l'écran, seulement si quelque chose a changé."""
    global page
    if not releve.ready:
        details += ('fichier plein' if releve.full else 'sans fichier',)
    if (valeur, details) == page:
        return
    page = (valeur, details)
    ecran.clear()
    ecran.title('Inverse carré')
    if valeur in ('--', '...'):
        ecran.value(valeur)
    else:
        ecran.value(valeur, unit='%')
    ecran.subtitle(*details)
    ecran.show()


def lire_distance():
    """La distance de la lampe au module en mm, ou None."""
    mm = distance.read()
    return mm + DECALAGE_MM if mm > 0 else None


def attendre(depart, duree_ms):
    """Attend la fin exacte de la durée ; False si A est appuyé."""
    while not boutons.was_pressed('A'):
        reste = duree_ms - ticks_diff(ticks_ms(), depart)
        if reste <= 0:
            return True
        sleep_ms(min(PAUSE_MS, reste))
    return False


def mesurer(avec_distance):
    """Rend (raison du refus ou None, lumière, son écart-type, distance), ou None si A l'arrête."""
    # La même page pour le fond et pour un point : l'écran éclaire aussi le module.
    afficher('...', 'Mesure', 'A : arrêter')
    if not attendre(ticks_ms(), ATTENTE_MS):
        return None
    lumieres = []
    distances = []
    manques = 0
    if avec_distance:
        lire_distance()  # à jeter : elle peut dater d'avant l'attente
    while len(lumieres) < LECTURES:
        depart = ticks_ms()
        lumiere = capteur.light_level()
        mm = lire_distance() if avec_distance else 0
        absent = lumiere != lumiere  # nan
        if absent or mm is None:
            manques += 1
            if manques > MANQUES_MAX:
                return 'Solar absent' if absent else 'Carton non vu', 0, 0, 0
        else:
            lumieres.append(lumiere)
            distances.append(mm)
        if not attendre(depart, LECTURE_MS):
            return None
    lumiere, ecart = moyenne_et_ecart(lumieres)
    mm, ecart_mm = moyenne_et_ecart(distances)
    detail = f', distance {ecart_mm:.1f} mm' if avec_distance else ''
    print(f'Écart-type : lumière {ecart:.2f} point{detail}')
    refus = refus_lumiere(lumieres, lumiere, ecart)
    if not refus and ecart_mm > ECART_MM:
        refus = 'Distance varie'
    return refus, lumiere, ecart, mm


def mesurer_fond():
    """Mesure la lumière sans la lampe ; False si A l'arrête."""
    global fond
    mesure = mesurer(False)
    if not mesure:
        return False
    if mesure[0]:
        afficher('--', mesure[0], 'fond refusé')
    else:
        fond = mesure[1]
        afficher(f'{fond:.2f}', 'fond mesuré', 'allumer lampe')
    return True


def mesurer_point():
    """Mesure et enregistre un point ; False si A l'arrête."""
    global point
    if fond is None:
        afficher('--', 'Fond à mesurer', 'B : fond')
        return True
    mesure = mesurer(True)
    if not mesure:
        return False
    refus, lumiere, ecart, mm = mesure
    ligne = calculer(lumiere, fond, mm)
    if not refus and (lumiere - fond <= max(ecart, 0.005) or ligne[4] <= 0):
        refus = 'Trop sombre'
    if refus:
        afficher('--', refus, 'point refusé')
        return True
    point += 1
    releve.retry()  # après une écriture refusée : un nouvel essai par point
    plein = releve.full
    releve.record(point, *ligne)
    if releve.full and not plein:
        attendre(ticks_ms(), ATTENTE_MS)  # la consigne de releve.py
    afficher(ligne[3], f'{point} : {ligne[0]} cm', f'prod. {ligne[4]}')
    return True


def afficher_direct():
    """La lumière et la distance du moment, pour placer le support."""
    lumiere = capteur.light_level()
    mm = lire_distance()
    absent = lumiere != lumiere
    if absent:
        detail = 'Solar absent'
    elif fond is None:
        detail = 'lampe éteinte'
    elif mm is None:
        detail = 'Carton non vu'
    else:
        detail = f'à {mm / 10:.1f} cm'
    action = 'B : fond' if fond is None else 'A point B fond'
    afficher('--' if absent else f'{lumiere:.1f}', detail, action)


releve = Recorder('CARRE', 'point;distance_cm;lumiere_pct;fond_pct;corrigee_pct;produit', ecran)
capteur = SolarSensor()
distance = Distance()
distance.set_fast()  # une mesure en 40 ms, jusqu'à environ 1,3 m

page = None
fond = None  # lumière sans la lampe, en %
point = 0
resultat = False  # l'écran montre un résultat
capteur.light_level()  # la recherche du module (0,6 s) se fait ici, avant la première page
boutons.was_pressed('A')  # un appui pendant le démarrage ne compte pas
boutons.was_pressed('B')
afficher_direct()
dessin = ticks_ms()

while True:
    appui_a = boutons.was_pressed('A')
    appui_b = boutons.was_pressed('B')
    if appui_a or appui_b:
        resultat = mesurer_point() if appui_a else mesurer_fond()
        boutons.was_pressed('A')  # oublie les appuis pendant la mesure
        boutons.was_pressed('B')
        dessin = ticks_ms()
        if not resultat:
            afficher_direct()
    elif ticks_diff(ticks_ms(), dessin) >= (RESULTAT_MS if resultat else AFFICHAGE_MS):
        resultat = False
        dessin = ticks_ms()
        afficher_direct()
    sleep_ms(PAUSE_MS)
