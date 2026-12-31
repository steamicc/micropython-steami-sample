"""ExAO : mesurer la puissance d'une éolienne qui soulève une masse.

D'après la fiche Construire une machine éolienne à 50 g du projet The Dexter Lab (Wiki@LAB), CC BY-SA 4.0.

L'éolienne enroule un fil et soulève une masse. Le capteur de distance de la carte suit la hauteur
de la masse, un module Jacdac Magnet Sensor compte les tours de l'axe. À la fin de la montée, l'écran
donne la puissance mécanique utile : puissance = masse × 9,81 × hauteur / durée.

Régler d'abord `MASSE_KG`, en tête du programme : tout ce qui est soulevé, pesé ensemble. Le bouton A
lance un essai : ne pas toucher la masse pendant « Ne pas bouger » (hauteur 0), puis allumer le
ventilateur à « Lancer le vent ». L'essai s'arrête seul quand la hauteur ne change plus pendant 2 s,
ou après 60 s ; A l'abandonne. L'écran dit « À recommencer » si le départ n'a pas été vu ou si la
masse est redescendue. L'attente du vent et l'arrêt ne comptent pas dans la durée.

Montage : la carte immobile sous la masse, capteur de distance vers le haut, ou au-dessus, vers le
bas ; la protéger d'une chute. Fixer à une petite masse un carton clair et plat, face au capteur, et
garder le fil et les mains hors de sa vue. Coller un aimant sur l'axe, le Magnet Sensor juste à côté.

À la fin de l'essai, les mesures vont dans le fichier LEVAGE.CSV du disque USB de la carte et sur la
console série : `temps_ms;hauteur_mm;tours`. La carte ne garde qu'un seul fichier : si celui d'un
autre programme est là, B l'efface, A continue sans fichier. Tenir B au démarrage jusqu'au message
« Effacement » pour repartir de zéro. Pour voir le fichier sur le lecteur STEAMI, débrancher le câble
USB et la batterie, puis rebrancher. Il est plein après une vingtaine d'essais courts.

Viser une montée de plusieurs secondes, à plus de 1 centimètre par seconde. Si la durée affichée
dépasse la montée observée, mieux fixer le carton.

Matériel : une éolienne qui enroule un fil, une masse (50 g dans la fiche d'origine), un ventilateur,
un carton clair, un aimant et le module Magnet Sensor du kit Jacdac A de KittenBot.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.86.1 ou plus récent, à jour, comme la bibliothèque.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from array import array
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Distance, Screen, Steami

# L'écran en premier : son image est allouée par begin(), avant que le tas se morcelle.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

from jacdac import MagnetSensor  # noqa: E402

from releve import Recorder  # noqa: E402

MASSE_KG = 0.05  # tout ce qui est soulevé : masse, crochet, carton
PESANTEUR = 9.81
SEUIL_DEPART_MM = 30  # la montée a commencé (garder plus de 2 fois TOLERANCE_MM)
TOLERANCE_MM = 10  # la hauteur « ne change plus » si elle varie de moins que cela...
IMMOBILE_MS = 2000  # ... pendant cette durée
REPOS_MS = 1000  # avant la montée, un arrêt de cette durée est le nouveau départ
MESURES_MONTEE = 3  # une montée plus courte n'a pas de durée exploitable
DUREE_MAX_S = 60
MESURES_MAX = DUREE_MAX_S * 12  # place réservée, plus que ne donne le capteur
MESURES_ZERO = 5  # mesures pour la hauteur 0
ATTENTE_ZERO_MS = 4000
ATTENTE_CAPTEUR_MS = 500
AFFICHAGE_MS = 500
PAUSE_MS = 2

TITRE = 'Levage éolien'
DEMARRER = 'A : démarrer'

# Réservés une fois pour toutes : une liste qui grandit finirait par manquer de mémoire.
temps = array('i', bytes(4 * MESURES_MAX))
hauteurs = array('i', bytes(4 * MESURES_MAX))
tours = array('i', bytes(4 * MESURES_MAX))  # -1 : Magnet Sensor débranché


def puissance_mw(masse_kg, hauteur_mm, duree_ms):
    """Puissance en mW ; des millimètres par milliseconde sont des mètres par seconde."""
    return masse_kg * PESANTEUR * hauteur_mm / duree_ms * 1000


def lisser(valeurs, i, n):
    """Médiane de la valeur i et de ses voisines : une mesure fausse isolée disparaît."""
    if i == 0 or i >= n - 1:
        return valeurs[i]
    a, b, c = valeurs[i - 1], valeurs[i], valeurs[i + 1]
    return max(min(a, b), min(max(a, b), c))


def debut_immobile(valeurs, n):
    """Indice à partir duquel les n premières valeurs ne changent plus, jusqu'à la dernière."""
    debut = n - 1
    mini = maxi = valeurs[debut]
    while debut > 0:
        valeur = lisser(valeurs, debut - 1, n)
        mini = min(mini, valeur)
        maxi = max(maxi, valeur)
        if maxi - mini > TOLERANCE_MM:
            break
        debut -= 1
    return debut


def orienter(valeurs, n):
    """Compte la montée en positif, que la distance ait augmenté ou diminué."""
    extreme = 0
    for i in range(1, n - 1):
        valeur = lisser(valeurs, i, n)
        if abs(valeur) > abs(extreme):
            extreme = valeur
    if extreme < 0:
        for i in range(n):
            valeurs[i] = -valeurs[i]


def hauteur_repos(instants, valeurs, fin, n):
    """Hauteur du dernier repos avant la montée : la masse a pu se décaler depuis la hauteur 0.

    Un arrêt plus haut que SEUIL_DEPART_MM fait partie de la montée, sauf s'il date du début.
    """
    for dernier in range(fin - 1, 1, -1):
        mini = maxi = lisser(valeurs, dernier, n)
        i = dernier
        while i > 0 and instants[dernier] - instants[i] < REPOS_MS:
            i -= 1
            valeur = lisser(valeurs, i, n)
            mini = min(mini, valeur)
            maxi = max(maxi, valeur)
            if maxi - mini > TOLERANCE_MM:
                break
        else:
            niveau = sorted(valeurs[i : dernier + 1])[(dernier + 1 - i) // 2]
            if instants[dernier] - instants[i] >= REPOS_MS and (
                niveau <= SEUIL_DEPART_MM or i == 0
            ):
                return niveau
    return 0  # montée partie tout de suite : le repos est celui de « Ne pas bouger »


def bornes(instants, valeurs, n):
    """Indices du début et de la fin de la montée, ou None si elle ne permet pas le calcul."""
    fin = debut_immobile(valeurs, n)
    if fin == 0:
        return None
    repos = hauteur_repos(instants, valeurs, fin, n)
    arrivee = lisser(valeurs, fin, n)
    if arrivee - repos < SEUIL_DEPART_MM:
        return None  # la masse est revenue au repos, ou plus bas
    debut = fin
    while lisser(valeurs, debut, n) > repos + TOLERANCE_MM:
        if debut == 0:
            return None  # la masse avait déjà bougé à la première mesure
        debut -= 1
        if lisser(valeurs, debut, n) - arrivee > SEUIL_DEPART_MM:
            return None  # la masse est redescendue avant de s'arrêter
    if fin - debut < MESURES_MONTEE:
        return None  # trop court pour une durée : main retirée, carton poussé
    return debut, fin


def afficher(valeur, *details, unite=None):
    """14 caractères au plus par ligne de détail, pour l'écran rond."""
    ecran.clear()
    ecran.title(TITRE)
    ecran.value(valeur, unit=unite)
    ecran.subtitle(*details)
    ecran.show()


def lire_distance():
    """Distance en mm (-1 : rien en vue), ou None si la mesure suivante n'est pas prête.

    Distance.read() seul attendrait la mesure, et deux tours rapides pendant cette attente ne
    compteraient que pour un.
    """
    global derniere_lecture
    try:
        prete = puce is not None and puce.data_ready()
    except OSError:
        prete = False
    if not prete and ticks_diff(ticks_ms(), derniere_lecture) < ATTENTE_CAPTEUR_MS:
        return None
    mm = distance.read()
    derniere_lecture = ticks_ms()
    return mm


def mesurer_zero():
    """Distance de départ (médiane de quelques mesures), ou None après avoir dit pourquoi."""
    afficher('...', 'Ne pas bouger', 'A : arrêter')
    depart = ticks_ms()
    lire_distance()  # la première mesure peut dater d'avant l'appui
    mesures = []
    while len(mesures) < MESURES_ZERO:
        if boutons.was_pressed('A'):
            return abandonner('Arrêté')
        if ticks_diff(ticks_ms(), depart) > ATTENTE_ZERO_MS:
            return abandonner('Pas de cible')
        mm = lire_distance()
        if mm is not None and mm > 0:
            mesures.append(mm)
        sleep_ms(PAUSE_MS)
    return sorted(mesures)[MESURES_ZERO // 2]


def abandonner(message, detail=DEMARRER):
    print(message)
    afficher('--', message, detail)


def suivre(zero):
    """Suit la montée ; rend (nombre de mesures, montée commencée, arrêt de la masse), ou None."""
    n = 0
    compte = 0
    monte = immobile = False
    hauteur = '--'
    aimant.was_detected()  # oublie les passages d'avant l'essai
    depart = ticks_ms()
    affiche = None
    while not immobile and n < MESURES_MAX:
        maintenant = ticks_diff(ticks_ms(), depart)
        if maintenant >= DUREE_MAX_S * 1000:
            break
        if boutons.was_pressed('A'):
            return abandonner('Arrêté')
        if aimant.was_detected():
            compte += 1
        mm = lire_distance()
        if mm is not None and mm <= 0:
            hauteur = '--'
        elif mm is not None:
            hauteur = abs(mm - zero)
            temps[n] = ticks_diff(ticks_ms(), depart)
            hauteurs[n] = mm - zero  # le sens de la montée n'est connu qu'à la fin
            tours[n] = compte if aimant.is_connected() else -1
            n += 1
            if not monte:
                monte = n > 2 and abs(lisser(hauteurs, n - 2, n)) >= SEUIL_DEPART_MM
            else:
                immobile = temps[n - 1] - temps[debut_immobile(hauteurs, n)] >= IMMOBILE_MS
        if affiche is None or maintenant - affiche >= AFFICHAGE_MS:
            affiche = maintenant
            if not monte:
                detail = 'Lancer le vent'
            elif aimant.is_connected():
                detail = f'tours : {compte}'
            else:
                detail = 'tours : --'
            afficher(hauteur, detail, 'A : arrêter', unite=None if hauteur == '--' else 'mm')
        sleep_ms(PAUSE_MS)
    return n, monte, immobile


def lignes(n):
    """Les lignes du fichier ; `nan` fait sauter celles sans Magnet Sensor (voir releve.py)."""
    for i in range(n):
        yield temps[i], hauteurs[i], tours[i] if tours[i] >= 0 else float('nan')


def essai():
    if not aimant.is_connected():
        return abandonner('Magnet Sensor', 'non branché')
    zero = mesurer_zero()
    if zero is None:
        return
    suivi = suivre(zero)
    if suivi is None:
        return
    n, monte, immobile = suivi
    if not monte:
        return abandonner('Pas de montée')
    orienter(hauteurs, n)
    releve.record_all(lignes(n), n)
    fichier = None
    if not releve.ready:
        fichier = 'fichier plein' if releve.full else 'sans fichier'
    if not immobile:
        return abandonner('Durée max.', fichier or DEMARRER)
    montee = bornes(temps, hauteurs, n)
    if montee is None:
        return abandonner('À recommencer', fichier or DEMARRER)
    debut, fin = montee
    hauteur = lisser(hauteurs, fin, n) - lisser(hauteurs, debut, n)
    duree = temps[fin] - temps[debut]
    puissance = f'{puissance_mw(MASSE_KG, hauteur, duree):.1f}'
    resume = f'{hauteur} mm {duree / 1000:.1f} s'
    if min(tours[i] for i in range(n)) < 0:
        detail = 'tours : --'
    else:
        detail = f'{tours[fin] - tours[debut]} tours'
    print('Puissance :', puissance, 'mW,', resume + ',', detail)
    afficher(puissance, resume, fichier or detail, unite='mW')


releve = Recorder('LEVAGE', 'temps_ms;hauteur_mm;tours', ecran)
distance = Distance()
distance.begin()
puce = Steami.vl53l1x()  # le capteur de distance, pour savoir si une mesure est prête
derniere_lecture = ticks_ms()
aimant = MagnetSensor()
aimant.is_connected()  # cherche le module tout de suite

afficher('--', DEMARRER)
boutons.was_pressed('A')
while True:
    if boutons.was_pressed('A'):
        essai()
        boutons.was_pressed('A')  # oublie un appui pendant l'écriture
    sleep_ms(PAUSE_MS * 10)
