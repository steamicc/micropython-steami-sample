"""Communication : arrosage automatique Jacdac.

Quand la terre est plus sèche que le seuil, une petite pompe arrose par petites doses : 3 secondes,
puis une pause de 20 secondes pour que l'eau descende, tant que l'humidité reste sous le seuil. La
molette du Dial Button règle le seuil, de 2 % par cran (30 % au départ). L'anneau montre l'humidité,
de 0 à 8 LED : bleu, ou orange sous le seuil.

Si 5 doses n'ont pas fait monter l'humidité d'au moins 3 points, la réserve est sans doute vide : la
pompe s'arrête, l'anneau devient rouge et l'écran demande « Réserve vide ? ». Remplir la réserve,
puis appuyer sur la molette. Si un module est débranché, la pompe s'arrête et l'écran le dit. Si le
module Relay redémarre, son contact s'ouvre : le programme le referme au tour suivant.

Matériel : les modules Moisture Sensor, Dial Button et LED Lights du Climate Action Kit de Forward
Education, les modules Relay et Power du kit Jacdac B de KittenBot, branchés sur le connecteur
Jacdac de la carte, l'écran, et une petite pompe de 5 V et 1 A au plus. Seule la sonde va dans la
terre : garder les composants et la carte au sec.

Alimentation : la pompe a sa propre pile ou alimentation, dont un fil passe par le contact du
relais. Ce contact accepte 5 V et 1 A au plus : ne JAMAIS y brancher le secteur. Les modules
demandent plus de courant que le connecteur de la carte n'en donne : brancher aussi le module Power
du kit B, avec son chargeur. Sans lui, le programme affiche une ligne J05.

Ne pas laisser fonctionner sans surveillance : si la carte s'arrête pendant une dose, le contact peut
rester fermé et la pompe continuer. Prendre une petite réserve, qui ne puisse rien inonder, et couper
l'alimentation de la pompe avant d'arrêter la carte ou de la reprogrammer.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.87.0 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, ouvre le contact et éteint l'anneau ; Ctrl-] quitte mpremote.

Pas encore essayé avec les vrais modules.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Screen
from steami_screen import LIGHT, RED, WHITE

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()

from jacdac import MoistureSensor, Relay, RgbRing, RotaryButton  # noqa: E402

SEUIL_DEPART = 30  # %
PAS = 2  # % par cran de la molette
CRANS_MAX = 10  # en un tour de boucle : au-delà, la molette a redémarré
DUREE_DOSE = 3000  # ms de pompe
DUREE_PAUSE = 20000  # ms pour que l'eau descende
DOSES_MAX = 5  # doses sans progrès avant l'alerte
PROGRES = 3  # points d'humidité gagnés qui prouvent que l'eau arrive
NB_LED = 8
RAPPEL = 10  # tours : l'image de l'anneau est renvoyée, au cas où il a redémarré

BLEU = (0, 0, 255)
ORANGE = (255, 100, 0)
ROUGE = (255, 0, 0)

REPOS = 'repos'
DOSE = 'dose'
PAUSE = 'pause'
ALERTE = 'alerte'
TEXTES = {REPOS: 'Pompe arrêtée', DOSE: 'Pompe en marche', PAUSE: 'Pause'}

capteur = MoistureSensor()
molette = RotaryButton()
anneau = RgbRing()
relais = Relay()


def decider(phase, ecoule, doses, depart, humidite, seuil, appui):
    """La suite de l'arrosage : (phase, doses, depart). La pompe ne tourne que pendant DOSE.

    ecoule : ms depuis le début de la phase. doses : nombre de doses depuis que l'humidité valait
    depart. humidite : nan sans mesure sûre (module débranché).
    """
    if phase == ALERTE:
        return (REPOS, 0, 0) if appui else (ALERTE, doses, depart)
    if humidite != humidite:  # nan : jamais d'arrosage, et le compte des doses est gardé
        return (PAUSE if phase == DOSE else phase), doses, depart
    if phase == DOSE:
        return (DOSE if ecoule < DUREE_DOSE else PAUSE), doses, depart
    if phase == PAUSE and ecoule < DUREE_PAUSE:
        return PAUSE, doses, depart
    if humidite >= seuil:
        return REPOS, 0, 0
    if doses == 0 or humidite >= depart + PROGRES:
        return DOSE, 1, humidite
    if doses >= DOSES_MAX:
        return ALERTE, doses, depart
    return DOSE, doses + 1, depart


def regler(seuil, crans):
    """Le seuil après avoir tourné la molette, entre 0 et 100 %."""
    return min(100, max(0, seuil + PAS * crans))


def suivre(seuil, repere, position):
    """Le seuil réglé par la molette, de repere à position. Un grand saut n'est pas une main."""
    if repere is None or not abs(position - repere) <= CRANS_MAX:  # ou nan
        return seuil
    return regler(seuil, position - repere)


def image(phase, humidite, seuil):
    """Ce que montre l'anneau : (nombre de LED allumées, couleur)."""
    if phase == ALERTE:
        return NB_LED, ROUGE
    if humidite != humidite:  # nan : pas de mesure
        return 0, BLEU
    return round(humidite * NB_LED / 100), ORANGE if humidite < seuil else BLEU


def module_absent(humidite, position):
    """Le nom du premier module qui manque, ou None."""
    if humidite != humidite:
        return 'Humidité'
    if position != position:
        return 'Dial Button'
    if not relais.is_connected():
        return 'Relais'
    if not anneau.is_connected():
        return 'Anneau'
    return None


def allumer(nombre, couleur):
    for i in range(NB_LED):
        anneau.set_pixel(i, couleur if i < nombre else (0, 0, 0))
    anneau.show()


def afficher(manquant, phase, humidite, seuil):
    ecran.clear()
    ecran.title('ARROSAGE')
    if manquant is not None:
        ecran.subtitle('Module absent', manquant, color=LIGHT)
    elif phase == ALERTE:
        ecran.subtitle('Réserve vide ?', 'Appuyer molette', color=RED)
    else:
        ecran.value(humidite, unit='%', color=WHITE)
        ecran.subtitle('Seuil {} %'.format(seuil), TEXTES[phase], color=LIGHT)
    ecran.show()


phase, doses, depart = REPOS, 0, 0
debut = ticks_ms()
seuil = SEUIL_DEPART
repere = None  # dernière position de la molette
pompe = False  # la pompe doit tourner
affiche = None  # ce que montre l'écran
dessin = None  # ce que montre l'anneau
tours = 0  # depuis le dernier envoi à l'anneau
try:
    relais.off()
    while True:
        position = molette.position()
        seuil = suivre(seuil, repere, position)
        repere = position  # nan : débranchée, elle repartira peut-être d'ailleurs
        humidite = capteur.moisture()
        manquant = module_absent(humidite, position)
        mesure = humidite if manquant is None else float('nan')
        ecoule = ticks_diff(ticks_ms(), debut)
        appui = molette.was_pressed()
        nouvelle, doses, depart = decider(phase, ecoule, doses, depart, mesure, seuil, appui)
        if nouvelle != phase:
            phase, debut = nouvelle, ticks_ms()

        # Un relais qui redémarre ouvre son contact : comparer son état à l'état voulu. L'ordre est
        # aussi envoyé à chaque changement, même si le relais ne répond pas à la question.
        voulu = phase == DOSE
        if voulu != pompe or voulu != relais.is_on():
            pompe = voulu
            if pompe:
                relais.on()
            else:
                relais.off()

        if not anneau.is_connected():
            dessin = None  # à renvoyer quand il revient
        elif image(phase, humidite, seuil) != dessin or tours >= RAPPEL:
            dessin = image(phase, humidite, seuil)
            tours = 0
            allumer(*dessin)

        niveau = None if humidite != humidite else round(humidite)
        if affiche != (manquant, phase, niveau, seuil):
            affiche = (manquant, phase, niveau, seuil)
            afficher(manquant, phase, niveau, seuil)
        tours += 1
        sleep_ms(200)
finally:
    relais.off()
    anneau.clear()
