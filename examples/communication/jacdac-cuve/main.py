"""Communication : récupérateur d'eau de pluie Jacdac.

Le module Sonar Sensor, placé au-dessus de l'eau et dirigé vers le bas, mesure la distance jusqu'à
la surface. L'écran affiche le niveau de la cuve en pourcentage et l'anneau allume de 0 à 8 LED en
bleu. Sous 20 %, l'anneau passe au rouge et un bip sonne une fois ; il faut remonter au-dessus de
25 % pour revenir à la normale : cet écart évite les bips répétés. Des vagues ou un écho peuvent
faire sauter la distance : le programme garde la médiane des 5 dernières mesures.

Réglage : appuyer sur A quand la distance correspond à la cuve vide, sur B quand elle correspond à
la cuve pleine. Au départ, vide = 100 cm et pleine = 20 cm. La distance « vide » doit dépasser la
distance « pleine » d'au moins 5 cm, sinon le réglage est refusé. Pour une petite cuve, enregistrer
d'abord la distance « pleine ». Le réglage est oublié quand le programme s'arrête.

Pour essayer sans cuve : poser une feuille ou un livre sur la table, tenir le module au-dessus,
dirigé vers le bas, puis le monter et le descendre.

Matériel : le module Sonar Sensor du Climate Action Kit de Forward Education et un anneau de LED
(LED Lights du même kit, ou RGB Ring du kit Jacdac A de KittenBot), branchés sur le connecteur
Jacdac de la carte, l'écran, les boutons A et B, et le buzzer. Garder les modules et la carte au
sec, hors de portée de l'eau et de la pluie. Sans un des modules, le programme continue avec
l'autre ; sans le Sonar Sensor, l'écran le dit et l'anneau s'éteint.

Alimentation : les modules sont alimentés par le connecteur Jacdac de la carte ; la bibliothèque y
limite le courant de l'anneau.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.87.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme et éteint l'anneau ; Ctrl-] quitte mpremote.

Pas encore essayé avec les vrais modules.
"""

from time import sleep_ms

from steami import Buttons, Screen, no_tone, tone
from steami_screen import LIGHT, RED, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

from jacdac import RgbRing, SonarSensor  # noqa: E402

VIDE = 100  # cm entre le module et l'eau, cuve vide, avant le réglage
PLEINE = 20  # cm, cuve pleine
ECART_MIN = 5  # cm au moins entre « vide » et « pleine »
SEUIL_ALERTE = 20  # %, en dessous : alerte
SEUIL_REPRISE = 25  # %, au-dessus : fin de l'alerte
MESURES = 5  # nombre de mesures de la médiane
NB_LED = 8
BLEU = (0, 0, 255)
ROUGE = (255, 0, 0)
ETEINT = (0, 0, 0)
RAPPEL = 10  # tours : l'image de l'anneau est renvoyée, au cas où il a redémarré
DUREE_REFUS = 8  # tours de 200 ms pendant lesquels le refus reste affiché

capteur = SonarSensor()
anneau = RgbRing()


def mediane(valeurs):
    """La valeur du milieu : un saut isolé ne compte pas."""
    return sorted(valeurs)[len(valeurs) // 2]


def niveau(distance, vide, pleine):
    """Le niveau de la cuve de 0 à 100, ou None sans mesure."""
    if distance != distance:  # nan : le module est débranché
        return None
    return round(min(100, max(0, (vide - distance) * 100 / (vide - pleine))))


def reglage_valide(vide, pleine):
    """True si « vide » est assez loin de « pleine »."""
    return vide - pleine >= ECART_MIN


def est_basse(basse, pourcent):
    """True si la réserve est basse ; basse dit si elle l'était déjà."""
    if basse:
        return pourcent <= SEUIL_REPRISE
    return pourcent < SEUIL_ALERTE


def led_allumees(pourcent, basse):
    """Le nombre de LED à allumer : toutes pendant l'alerte, aucune sans mesure."""
    if pourcent is None:
        return 0
    if basse:
        return NB_LED
    return round(pourcent * NB_LED / 100)


def dessiner_anneau(nombre, couleur):
    for i in range(NB_LED):
        anneau.set_pixel(i, couleur if i < nombre else ETEINT)
    anneau.show()


def afficher(pourcent, basse, refus):
    ecran.clear()
    ecran.title('CUVE')
    if pourcent is None:
        ecran.subtitle('Module absent', color=LIGHT)
    else:
        ecran.value(pourcent, unit='%', color=RED if basse else WHITE)
        if refus:
            ecran.subtitle('Réglage refusé', color=LIGHT)
        elif basse:
            ecran.subtitle('Réserve basse', color=RED)
        else:
            ecran.subtitle('A : vide', 'B : pleine', color=LIGHT)
    ecran.show()


vide, pleine = VIDE, PLEINE
lectures = []  # les dernières distances
basse = False
refus = 0
affiche = None  # ce que montre l'écran
image = None  # ce que montre l'anneau
tours = 0  # depuis le dernier envoi à l'anneau
try:
    while True:
        distance = capteur.distance()
        regler_vide = boutons.was_pressed('A')
        regler_pleine = boutons.was_pressed('B')
        absent = distance != distance
        if absent:
            lectures.clear()
            refus = 0
        else:
            lectures.append(distance)
            if len(lectures) > MESURES:
                lectures.pop(0)

        # Au début, et après un débranchement, attendre d'avoir assez de mesures.
        if absent or len(lectures) == MESURES:
            pourcent = None
            if not absent:
                distance = mediane(lectures)
                if regler_vide:
                    if reglage_valide(distance, pleine):
                        vide, refus = distance, 0
                    else:
                        refus = DUREE_REFUS
                if regler_pleine:
                    if reglage_valide(vide, distance):
                        pleine, refus = distance, 0
                    else:
                        refus = DUREE_REFUS
                pourcent = niveau(distance, vide, pleine)
                avant, basse = basse, est_basse(basse, pourcent)
                if basse and not avant:
                    tone(880, 200)

            alerte = basse and not absent
            if affiche != (pourcent, alerte, refus > 0):
                affiche = (pourcent, alerte, refus > 0)
                afficher(pourcent, alerte, refus > 0)

            if anneau.is_connected():
                nouvelle = (led_allumees(pourcent, alerte), ROUGE if alerte else BLEU)
                tours += 1
                if nouvelle != image or tours >= RAPPEL:
                    image = nouvelle
                    tours = 0
                    dessiner_anneau(*image)
            else:
                image = None  # à redessiner quand l'anneau revient
            refus = max(0, refus - 1)
        sleep_ms(200)
finally:
    no_tone()
    anneau.clear()
