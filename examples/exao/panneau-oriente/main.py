"""ExAO : comparer un panneau qui suit la lumière et un panneau fixe.

D'après la fiche Construire un panneau solaire auto-orientable du projet The Dexter Lab (Wiki@LAB), CC BY-SA 4.0.

Un servo tourne un bras qui porte le panneau et deux modules Light Sensor, un de chaque côté d'une
cloison. Mode « suit » : tant qu'un côté reçoit plus de lumière que l'autre, le bras tourne vers lui,
de 1 degré toutes les 0,2 seconde au plus. Mode « fixe » : le bras reste au milieu. La moyenne des
deux lumières, en grand sur l'écran, sert à comparer les deux modes.

A démarre une série, A l'arrête. Le bras va d'abord lentement au milieu, puis les mesures commencent.
À l'arrêt seulement :
- la croix (gauche ou droite) change de mode ;
- B échange les deux capteurs, si le bras fuit la lumière (à refaire après un redémarrage).

L'écran montre l'angle du bras, puis la lumière à gauche (G) et à droite (D). Pour comparer : une série
par mode, avec la même lampe, aux mêmes places et pendant la même durée.

Une ligne toutes les 2 secondes, dans le fichier PANNEAU.CSV du disque USB de la carte et sur la
console série : `serie;mode;temps_s;angle;gauche_pct;droite_pct`. La puce de la carte ne garde qu'un
seul fichier, partagé avec les autres programmes : si un autre fichier est là, l'écran le dit (B
l'efface, A continue sans fichier). Après un redémarrage, les lignes s'ajoutent à la suite, après une
ligne vide, et les séries repartent de 1. Pour un fichier vide, tenir B pendant le démarrage jusqu'au
message « Effacement ». Pour voir le fichier sur le lecteur STEAMI, débrancher le câble USB, et aussi
la batterie si elle est branchée, puis rebrancher (le bouton Reset ne suffit pas). Le fichier est
limité à 16 000 octets, soit au moins 18 minutes de mesures en tout ; ensuite, « fichier plein » : les
mesures continuent sur la console. « sans fichier » : pas de disque au démarrage (redémarrer la
carte), choix « sans fichier », ou écriture refusée (nouvel essai à la série suivante).

Module absent, « Surcharge » ou « Power inactif » (vérifier le chargeur) : l'écran le dit, le bras
s'arrête et rien n'est écrit ; la série reprend seule, et le temps a continué. L'absence du module
Power est vue après 2 secondes. Chaque capteur garde son côté quand il est rebranché.

Premier mouvement : si le module Servo ne tient pas encore le bras, celui-ci va d'un coup au milieu.
Le placer à la main vers le milieu avant de brancher le chargeur, et écarter les doigts. À l'arrêt et
après Ctrl-C, le module tient le bras où il est ; débrancher le chargeur pour le libérer.

La mesure est un pourcentage de la plus grande valeur du module, ni un éclairement en lux, ni une
énergie. Deux capteurs diffèrent un peu sous la même lumière : la zone morte (ZONE_MORTE) évite que le
bras bouge pour si peu. L'augmenter si le bras hésite, la diminuer s'il ne suit pas une lumière faible.
Si les deux côtés restent à leur maximum, éloigner la lampe.

Matériel : deux modules Light Sensor (kit Jacdac A de KittenBot), les modules Servo et Power (kit B),
le chargeur du module Power et un servo sur la sortie 1. Sans module Power, le bras ne bouge pas : le
connecteur de la carte ne donne pas assez de courant pour un servo.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.86.1 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from struct import unpack
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

from jacdac import LightSensor, PowerModule, Servo, get_bus  # noqa: E402
from releve import Recorder  # noqa: E402

ZONE_MORTE = 3  # écart de lumière (en points de %) qui ne fait pas bouger le bras
ANGLE_MIN = 30  # limites du bras, en degrés
ANGLE_MAX = 150
MILIEU = 90
PAS_DEG = 1  # au plus un pas par cycle
CYCLE_MS = 200
PERIODE_S = 2  # une ligne du fichier toutes les 2 secondes
SORTIE = 1  # sortie du module Servo
REPOS = 5  # cycles d'attente au milieu avant la première mesure

AFFICHAGE_MS = 1000
RAPPEL_MS = 1000  # renvoyer un angle inchangé : le module a pu redémarrer
SURCHARGE_MS = 5000  # durée du message
PAUSE_MS = 20
CLASSE_SERVO = 0x12FC9103
NAN = float('nan')

ARRET = 0
PLACEMENT = 1  # le bras va au milieu
SERIE = 2
MODES = ('suit', 'fixe')


def prochaine_echeance(temps_ms):
    """Le multiple suivant de la période : un retard ne décale pas les autres lignes."""
    periode_ms = PERIODE_S * 1000
    return (temps_ms // periode_ms + 1) * periode_ms


def vers_la_lumiere(angle, gauche, droite):
    """L'angle suivant : un pas vers le côté le plus éclairé, dans les limites."""
    ecart = droite - gauche
    if abs(ecart) <= ZONE_MORTE:
        return angle
    pas = PAS_DEG if ecart > 0 else -PAS_DEG
    return max(ANGLE_MIN, min(ANGLE_MAX, angle + pas))


def approcher(angle, but):
    """L'angle suivant sur le chemin du but, un pas à la fois."""
    if abs(but - angle) <= PAS_DEG:
        return but
    return angle + (PAS_DEG if but > angle else -PAS_DEG)


def attribuer(cotes, presents):
    """Les identifiants [gauche, droite] ; `presents` : les modules qui répondent.

    Un module débranché garde son côté. Quand les deux capteurs sont là, un module inconnu prend la
    place de celui qui manque.
    """
    if len(presents) < 2:
        return cotes
    nouveaux = [m for m in presents if m not in cotes]
    return [m if m in presents else nouveaux.pop(0) for m in cotes]


def lire():
    """Les lumières à gauche et à droite, en pourcentage (nan sans réponse)."""
    global cotes
    lumieres = {}
    for capteur in capteurs:
        module = capteur.device_id()
        if module:
            lumieres[module] = capteur.light_level()
    cotes = attribuer(cotes, sorted(lumieres))
    return [lumieres.get(module, NAN) for module in cotes]


def module_servo():
    """Le module Servo sur le bus Jacdac, ou None."""
    trouves = [m for m in get_bus().devices() if m.id.hex() == servo.device_id()]
    return trouves[0] if trouves else None


def angle_tenu():
    """L'angle que le module tient déjà (programme relancé), ou None."""
    module = module_servo()
    sorties = [i + 1 for i, c in enumerate(module.services if module else ()) if c == CLASSE_SERVO]
    if len(sorties) >= SORTIE:
        active, position = [get_bus().get(module, sorties[SORTIE - 1], r) for r in (0x01, 0x02)]
        if active and active[0] and position and len(position) == 4:
            return round(unpack('<i', position)[0] / 65536)
    return None


def commander(nouveau, ligne=False):
    """Envoie l'angle s'il change, avant une ligne et de temps en temps ; False sans réponse."""
    global angle, envoi
    if nouveau == angle and not ligne and ticks_diff(ticks_ms(), envoi) < RAPPEL_MS:
        return True
    module = module_servo()
    if module:
        module.mute = False  # True : pas de réponse
        servo.set_angle(nouveau)
    if not module or module.mute:
        return False  # `angle` reste celui que le bras a reçu
    angle = nouveau
    envoi = ticks_ms()
    return True


def chercher_defaut():
    """Ce qui empêche de mesurer (texte de l'écran), ou None."""
    global surcharge, controle, courant
    maintenant = ticks_ms()
    if ticks_diff(maintenant, controle) >= AFFICHAGE_MS:
        controle = maintenant
        courant = alimentation.status()
        if alimentation.was_overloaded() or courant == 'OVERLOAD':
            surcharge = SURCHARGE_MS
        elif surcharge > 0:
            surcharge -= AFFICHAGE_MS
    if surcharge > 0:
        return 'Surcharge'
    if not alimentation.is_connected():
        return 'Power absent'
    if courant == 'DISALLOWED':
        return 'Power inactif'
    module = module_servo()
    if not module or module.mute:
        return 'Servo absent'
    if gauche != gauche or droite != droite:  # nan
        return 'Capteur absent'
    return None


def afficher():
    """Redessine l'écran, seulement si quelque chose a changé."""
    global page
    moyenne = (gauche + droite) / 2
    valeur = '--' if moyenne != moyenne else f'{moyenne:.1f}'
    if defaut:
        details = [defaut]
    elif etat == PLACEMENT:
        details = ['vers le milieu']
    else:
        details = [f'G{gauche:.0f} D{droite:.0f}']
        if etat == SERIE:
            details[0] = f'{angle}° {details[0]}'
    if not releve.ready:
        details.append('fichier plein' if releve.full else 'sans fichier')
    details.append('A : démarrer' if etat == ARRET else 'A : arrêter')
    nouvelle = (mode, valeur, details)
    if nouvelle == page:
        return
    page = nouvelle
    ecran.clear()
    ecran.title('Panneau ' + MODES[mode])
    ecran.value(valeur, unit=None if valeur == '--' else '%')
    ecran.subtitle(*details)
    ecran.show()


releve = Recorder('PANNEAU', 'serie;mode;temps_s;angle;gauche_pct;droite_pct', ecran)
capteurs = (LightSensor(0), LightSensor(1))
servo = Servo(output=SORTIE)
alimentation = PowerModule()

page = None
cotes = [None, None]  # identifiants des modules à gauche et à droite
etat = ARRET
mode = 0
serie = 0
angle = None  # dernier angle reçu par le servo, ou None
surcharge = 0
temps_ms = echeance = repos = 0
gauche, droite = lire()  # la recherche des modules (0,6 s) se fait ici
envoi = ticks_ms()
controle = envoi - AFFICHAGE_MS  # lire le module Power dès maintenant
defaut = chercher_defaut()
for bouton in ('A', 'B', 'LEFT', 'RIGHT'):
    boutons.was_pressed(bouton)  # un appui pendant le démarrage ne compte pas
afficher()
avant = cycle = dessin = ticks_ms()

while True:
    maintenant = ticks_ms()
    # De petits écarts : le temps reste juste même quand ticks_ms() repart de 0.
    temps_ms += ticks_diff(maintenant, avant)
    avant = maintenant

    # Tout lire à chaque tour : un appui ignoré ne ressort pas plus tard.
    appui = boutons.was_pressed('A')
    echange = boutons.was_pressed('B')
    croix = boutons.was_pressed('LEFT') | boutons.was_pressed('RIGHT')
    if appui:
        etat = PLACEMENT if etat == ARRET else ARRET
        repos = REPOS
    elif etat == ARRET and echange:
        cotes.reverse()
    elif etat == ARRET and croix:
        mode = 1 - mode
    else:
        appui = echange = croix = False
    change = appui or echange or croix

    if change or ticks_diff(maintenant, cycle) >= CYCLE_MS:
        cycle = maintenant
        ancien = (etat, defaut)
        gauche, droite = lire()
        defaut = chercher_defaut()

        if etat == PLACEMENT and not defaut:
            if angle == MILIEU:
                repos -= 1
                commander(MILIEU)
            else:
                depart = angle_tenu() if angle is None else angle
                commander(MILIEU if depart is None else approcher(depart, MILIEU))
            if repos < 0:
                etat = SERIE
                serie += 1
                temps_ms = echeance = 0
                releve.retry()  # écriture refusée : un essai par série

        if etat == SERIE and not defaut:
            # Le bras part avant l'écriture, de durée variable : ses pas restent réguliers. La ligne
            # garde l'angle où la lumière a été lue.
            ligne = (angle, f'{gauche:.1f}', f'{droite:.1f}')
            due = temps_ms >= echeance
            but = MILIEU if mode else vers_la_lumiere(angle, gauche, droite)
            if commander(but, due) and due:
                echeance = prochaine_echeance(temps_ms)
                releve.record(serie, MODES[mode], temps_ms // 1000, *ligne)

        if change or ancien != (etat, defaut) or ticks_diff(maintenant, dessin) >= AFFICHAGE_MS:
            dessin = maintenant
            afficher()
    sleep_ms(PAUSE_MS)
