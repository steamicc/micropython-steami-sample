"""ExAO : suivre l'ensoleillement au fil d'une journée avec un module Light Sensor.

D'après la fiche Étudier un panneau solaire sur une journée et la fiche Étudier l'énergie de la lumière du projet The Dexter Lab (Wiki@LAB), CC BY-SA 4.0.

L'écran montre la lumière reçue par le module, en pourcentage, mise à jour chaque seconde. Le
bouton A démarre le relevé : une mesure tout de suite, puis une toutes les 2 minutes (PERIODE_S). Un
nouvel appui sur A met le relevé en pause, un autre le reprend. Le temps continue pendant la pause, et
les mesures restent sur les mêmes instants : après une reprise, la suivante peut donc attendre jusqu'à
2 minutes.

Chaque mesure est écrite dans le fichier du disque USB de la carte, SOLEIL.CSV, et sur la console
série : `temps_s;lumiere_pct` (secondes depuis le premier appui sur A, pauses comprises). La puce de
la carte ne garde qu'un seul fichier, partagé avec les autres programmes : si un autre fichier est là,
l'écran le dit (B l'efface, A continue sans fichier). Les mesures s'ajoutent à la suite après un
redémarrage : une ligne vide sépare les deux relevés, le temps repart de 0, et il faut appuyer de
nouveau sur A. Pour repartir d'un fichier vide, tenir le bouton B pendant le démarrage jusqu'au
message « Effacement ». Pour voir le fichier sur le lecteur STEAMI, débrancher le câble USB, et aussi
la batterie si elle est branchée, puis rebrancher (le bouton Reset ne suffit pas).

Le fichier est limité à 16 000 octets, tous relevés cumulés : au moins 1 229 mesures (13 octets pour
la ligne la plus longue), soit 40 heures sans interruption. Pour deux relevés d'une journée, partir
d'un fichier vide. Quand il est plein, l'écran indique « fichier plein », rien n'est réessayé, et les
mesures continuent sur la console seulement : copier le fichier, puis l'effacer avec B au démarrage.

Sans fichier (pas de disque, écriture refusée, ou choix « sans fichier »), l'écran indique « sans
fichier » et les mesures continuent sur la console. Après une écriture refusée, le programme essaie
de nouveau à la mesure suivante.

Module débranché : l'écran affiche « -- » et le relevé reprend seul au rebranchement. Si le module ne
répond pas à l'instant d'une mesure, le programme essaie encore pendant 5 secondes, et `temps_s` donne
l'instant réel ; ensuite, cette mesure manque dans le fichier. Un débranchement de quelques secondes
entre deux mesures ne laisse aucune trace dans le fichier : remettre alors le module exactement à la
même place, sinon la suite du relevé ne se compare plus au début.

Ce que dit la mesure : le pourcentage est une fraction de la plus grande valeur que le module sait
donner. Ce n'est ni un éclairement en lux, ni une énergie ; il sert à comparer des moments mesurés
avec le même module, posé au même endroit et dans la même direction. Si la courbe reste plate à
sa valeur la plus haute en plein soleil, le module est peut-être saturé : le mettre derrière une
feuille de papier blanc, la même pendant tout le relevé, et recommencer.

Matériel : le module Light Sensor du kit Jacdac A de KittenBot, branché sur le connecteur Jacdac
de la carte. Toutes les révisions de la carte conviennent. Protéger la carte de la pluie et du soleil
direct : seul le module doit être exposé.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.86.1 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Pour un relevé sans ordinateur,
copier le programme sur la carte (`mpremote cp main.py releve.py :`) : il démarre alors avec elle.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

from jacdac import LightSensor  # noqa: E402
from releve import Recorder  # noqa: E402

PERIODE_S = 120  # une mesure écrite toutes les 120 secondes
ESSAIS_MS = 5000  # sans réponse du module à l'instant prévu : nouveaux essais pendant ce temps
AFFICHAGE_MS = 1000
PAUSE_MS = 20

ARRET = 0
RELEVE = 1
PAUSE = 2
ACTIONS = ('A : démarrer', 'A : pause', 'A : reprendre')  # ce que fait A, pour chaque état

capteur = LightSensor()
releve = Recorder('SOLEIL', 'temps_s;lumiere_pct', ecran)
page = None


def prochaine_echeance(temps_ms):
    """Le premier multiple de la période après temps_ms : un retard ne décale pas les suivantes."""
    periode_ms = PERIODE_S * 1000
    return (temps_ms // periode_ms + 1) * periode_ms


def lire():
    """La lumière en pourcentage, en texte (une décimale), ou None sans module."""
    lumiere = capteur.light_level()
    if lumiere != lumiere:  # nan : module absent ou débranché
        return None
    return '{:.1f}'.format(lumiere)


def afficher(etat, valeur, ecrites):
    """Redessine l'écran, seulement si quelque chose a changé."""
    global page
    details = [ACTIONS[etat]]
    if not releve.ready:
        details.insert(0, 'fichier plein' if releve.full else 'sans fichier')
    elif etat == RELEVE:
        details.insert(0, f'{ecrites} mesure{"s" if ecrites > 1 else ""}')
    elif etat == PAUSE:
        details.insert(0, 'en pause')
    nouvelle = (valeur, details)
    if nouvelle == page:
        return
    page = nouvelle
    ecran.clear()
    ecran.title('Soleil')
    if valeur is None:
        ecran.value('--')
    else:
        ecran.value(valeur, unit='%')
    ecran.subtitle(*details)
    ecran.show()


etat = ARRET
temps_ms = 0  # depuis le premier démarrage, pauses comprises
echeance = 0
ecrites = 0
attendue = False  # la mesure prévue n'a pas encore eu de réponse, on essaie de nouveau
valeur = lire()  # la recherche du module (0,6 s) se fait ici, avant l'appui sur A
boutons.was_pressed('A')  # un appui pendant le démarrage ne compte pas
afficher(etat, valeur, ecrites)
avant = lecture = ticks_ms()

while True:
    maintenant = ticks_ms()
    if etat != ARRET:
        # Additionner de petits écarts : le temps reste juste même quand ticks_ms() repart de 0.
        temps_ms += ticks_diff(maintenant, avant)
    avant = maintenant

    if boutons.was_pressed('A'):
        if etat == RELEVE:
            etat = PAUSE
        else:
            if etat == PAUSE:
                echeance = prochaine_echeance(temps_ms)
            attendue = False
            etat = RELEVE
        afficher(etat, valeur, ecrites)

    prevue = etat == RELEVE and temps_ms >= echeance
    if (prevue and not attendue) or ticks_diff(maintenant, lecture) >= AFFICHAGE_MS:
        lecture = maintenant
        valeur = lire()
        if prevue:
            attendue = valeur is None and temps_ms - echeance < ESSAIS_MS
            if not attendue:
                echeance = prochaine_echeance(temps_ms)
            if valeur is not None:
                if not releve.full:
                    releve.retry()  # après une écriture refusée : un nouvel essai par mesure
                if releve.record(temps_ms // 1000, valeur):
                    ecrites += 1
        afficher(etat, valeur, ecrites)
    sleep_ms(PAUSE_MS)
