"""ExAO : mesurer la vitesse de rotation d'une éolienne ou d'un anémomètre, en tours par minute.

D'après la fiche Construire une station météo complète et la fiche Construire une machine éolienne à 50 g du projet The Dexter Lab (Wiki@LAB), CC BY-SA 4.0.

Un aimant est fixé à la partie qui tourne ; le module Magnet Sensor, immobile, est posé là où
l'aimant passe une fois par tour. A démarre la mesure, puis la met en pause et la reprend. Toutes les
5 secondes, l'écran donne la vitesse de rotation en tours par minute. Comparer par exemple plusieurs
vitesses d'un ventilateur, ou plusieurs formes de pales.

Le calcul : la durée entre le dernier passage des 5 secondes précédentes et le dernier de celles-ci,
divisée par le nombre de tours faits entre les deux. C'est plus fin que de compter les tours en
5 secondes, où un tour de plus ou de moins change le résultat de 12 tours par minute. Sans passage
précédent utilisable (premier relevé, ou aimant passé pendant l'écriture du fichier), le calcul
part du premier passage des 5 secondes.

Aucun passage en 5 secondes : la vitesse affichée est 0. Un seul passage, sans passage précédent
utilisable : « Trop lent », rien n'est écrit. En dessous de 12 tours par minute, l'aimant peut ne pas
passer à chaque relevé : augmenter `FENETRE_S`. Si le module est débranché, l'écran indique « Capteur
absent », rien n'est écrit, et la mesure reprend seule au rebranchement. Un débranchement de moins de
2 secondes environ n'est pas vu et peut donner un relevé trop bas : refaire la série.

Chaque relevé est écrit dans le fichier du disque USB de la carte, EOLIENNE.CSV, et sur la console
série : `temps_s;tours_min`. Le temps part du premier appui sur A et compte aussi les pauses. La puce
de la carte ne garde qu'un seul fichier, partagé avec les autres programmes : si un autre fichier est
là, l'écran le dit (B l'efface, A continue sans fichier). Les nouveaux relevés s'ajoutent à la suite,
même après un redémarrage (une ligne vide sépare deux démarrages, et le temps repart de zéro) ; pour
repartir d'un fichier vide, tenir le bouton B pendant le démarrage jusqu'au message « Effacement ».
Le fichier est limité à 16 000 octets : à environ 10 octets par ligne (`1235;85.7`), de l'ordre de
1 600 relevés, soit un peu plus de 2 heures de mesure ; ensuite, l'écran indique « fichier plein ».
Pour voir le fichier sur le lecteur STEAMI, débrancher le câble USB, et aussi la batterie si elle est
branchée, puis rebrancher (le bouton Reset ne suffit pas). Sans fichier (pas de disque, écriture
refusée, ou choix « sans fichier »), l'écran indique « sans fichier ». Dans les deux cas, les mesures
continuent, visibles sur la console.

Ce que le programme suppose : un seul aimant, que le module signale une fois par tour. Avec plusieurs
aimants, les répartir régulièrement et changer `AIMANTS_PAR_TOUR`. La vitesse la plus grande que le
module peut suivre et l'exactitude de la mesure restent à vérifier : une vitesse qui baisse d'un coup
quand le vent augmente vient sans doute de passages manqués. Bien fixer l'aimant : il ne doit pas
pouvoir se détacher pendant la rotation.

Matériel : la carte, le module Magnet Sensor du kit Jacdac A de KittenBot, branché sur le connecteur
Jacdac de la carte, un aimant, et une éolienne ou un anémomètre.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.86.1 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

from steami import Buttons, Screen

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

from jacdac import MagnetSensor  # noqa: E402
from releve import Recorder  # noqa: E402

FENETRE_S = 5  # durée d'un relevé
AIMANTS_PAR_TOUR = 1
PAUSE_MS = 2

releve = Recorder('EOLIENNE', 'temps_s;tours_min', ecran)
capteur = MagnetSensor()
capteur.is_connected()  # cherche le module (0,6 s) avant le premier appui sur A


def tours_par_minute(passages, premier, dernier, precedent=None):
    """La vitesse d'après les passages d'un relevé (instants en ms).

    `precedent` est le dernier passage du relevé d'avant, ou None. Rend 0 sans passage, et None si un
    passage seul ne permet pas de calculer une durée.
    """
    if not passages:
        return 0
    if precedent is None:
        precedent = premier
        passages -= 1
    duree = ticks_diff(dernier, precedent)
    if not passages or duree <= 0:
        return None
    return 60000 * passages / (duree * AIMANTS_PAR_TOUR)


def afficher(valeur, detail, action):
    """Une page de l'écran (14 caractères au plus par ligne)."""
    ecran.clear()
    ecran.title('Éolienne')
    ecran.value(valeur, unit=None if valeur == '--' else 'tours/min')
    ecran.subtitle(detail, action)
    ecran.show()


def attendre_capteur():
    """Attend le module Jacdac ; rend False si A met en pause."""
    afficher('--', 'Capteur absent', 'A : pause')
    while not capteur.is_connected():
        if boutons.was_pressed('A'):
            return False
        sleep_ms(PAUSE_MS * 10)
    afficher('--', 'mesure...', 'A : pause')
    return True


def noter(depart, vitesse):
    """Écrit et affiche un relevé ; rend le texte de la vitesse."""
    if vitesse is None:
        afficher('--', 'Trop lent', 'A : pause')
        return '--'
    temps = (ticks_diff(ticks_ms(), depart) + 500) // 1000
    texte = f'{vitesse:.1f}'
    ecrit = releve.record(temps, texte)
    if ecrit:
        detail = f'{temps} s'
    else:
        detail = 'fichier plein' if releve.full else 'sans fichier'
    afficher(texte, detail, 'A : pause')
    return texte


def mesurer(depart):
    """Relevés à la suite, jusqu'à l'appui sur A ; rend la dernière valeur affichée."""
    texte = '--'
    afficher(texte, 'mesure...', 'A : pause')
    precedent = None
    manque = False  # un passage a eu lieu pendant l'écriture, à un instant inconnu
    passages = premier = dernier = 0
    capteur.was_detected()  # oublie un passage d'avant l'appui sur A
    debut = ticks_ms()
    while True:
        if boutons.was_pressed('A'):
            return texte
        if not capteur.is_connected():
            texte = '--'
            if not attendre_capteur():
                return texte
            capteur.was_detected()
            precedent = None
            manque = False
            passages = 0
            debut = ticks_ms()
        elif capteur.was_detected():
            dernier = ticks_ms()
            if not passages:
                premier = dernier
            passages += 1
        if ticks_diff(ticks_ms(), debut) >= FENETRE_S * 1000:
            if manque and not passages:
                vitesse = None
            else:
                vitesse = tours_par_minute(passages, premier, dernier, precedent)
            texte = noter(depart, vitesse)
            # L'écriture et l'affichage prennent du temps : un aimant passé pendant ce temps est
            # signalé, mais ni son instant ni le nombre de passages ne sont connus.
            manque = capteur.was_detected()
            precedent = dernier if passages and not manque else None
            passages = 0
            debut = ticks_add(debut, FENETRE_S * 1000)
            if ticks_diff(ticks_ms(), debut) >= FENETRE_S * 1000:
                debut = ticks_ms()
        sleep_ms(PAUSE_MS)


depart = None
boutons.was_pressed('A')
afficher('--', 'tours par min', 'A : démarrer')
while True:
    if boutons.was_pressed('A'):
        if depart is None:
            depart = ticks_ms()
        afficher(mesurer(depart), 'en pause', 'A : reprendre')
    sleep_ms(PAUSE_MS * 10)
