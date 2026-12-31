"""ExAO : mesurer la période d'un pendule, selon la longueur du fil ou la masse.

D'après la fiche Mesurer le temps au pendule du projet The Dexter Lab (Wiki@LAB), CC BY-SA 4.0.

Un aimant est fixé à la masse du pendule ; le module Magnet Sensor est posé là où la masse passe au
plus bas. Lâcher la masse, puis appuyer sur A : la série compte 21 passages de l'aimant, soit 20
demi-périodes (10 périodes, avec deux passages par période). L'écran montre le nombre de passages,
puis la période en secondes : la durée entre le premier et le dernier passage, divisée par 10.
Comparer ensuite plusieurs longueurs de fil, puis plusieurs masses, en notant à chaque série le
numéro d'essai et le réglage du pendule : le programme ne les connaît pas.

Le module n'a pas besoin d'être exactement au point le plus bas : à côté, les demi-périodes mesurées
sont tour à tour plus longues et plus courtes, mais leur somme sur un nombre entier de périodes
reste juste.

A pendant une série l'arrête. Si aucun aimant ne passe pendant 5 secondes en pleine série (pendule
arrêté, ou qui ne passe plus assez près), elle est annulée. L'écran le dit, et rien n'est écrit. Si
le module est débranché, l'écran indique « Capteur absent » ; au rebranchement, la série recommence
seule au premier passage. Un débranchement de moins de 2 secondes environ n'est pas vu et peut
fausser la mesure : refaire la série.

Un passage manqué, ou signalé deux fois, fausserait la période : le programme compare la durée de
chaque aller-retour à celle du précédent, et annule la série (« Passage manqué ») si l'une dépasse
l'autre de plus de 20 %. Il ne voit pas tout : tout au début ou tout à la fin de la série, un tel
passage peut lui échapper si l'aimant est loin du point le plus bas. Le nombre 20 n'est pas affiché :
dessiner l'écran à ce moment pourrait retarder la lecture du dernier passage.

Chaque série complète est écrite dans le fichier du disque USB de la carte, PENDULE.CSV, et sur la
console série : `essai;passages;periode_s` (les essais sont numérotés depuis le démarrage). La puce
de la carte ne garde qu'un seul fichier, partagé avec les autres programmes : si un autre fichier est
là, l'écran le dit (B l'efface, A continue sans fichier). Les nouveaux essais s'ajoutent à la suite,
même après un redémarrage (une ligne vide sépare deux démarrages) ; pour repartir d'un fichier vide,
tenir le bouton B pendant le démarrage jusqu'au message « Effacement ». Le fichier est limité à
16 000 octets : à environ 12 octets par ligne (`12;21;1.403`), de l'ordre de 1 200 séries ; ensuite,
l'écran indique « fichier plein ». Pour voir le fichier sur le
lecteur STEAMI, débrancher le câble USB, et aussi la batterie si elle est branchée, puis rebrancher
(le bouton Reset ne suffit pas). Sans fichier (pas de disque, écriture refusée, ou choix « sans
fichier »), l'écran indique « sans fichier ». Dans les deux cas, les séries continuent, visibles sur
la console.

Ce que le programme suppose : le module signale chaque passage de l'aimant une seule fois, et
l'aimant s'éloigne assez pour ne plus être vu entre deux passages. Une période deux fois trop courte
ou deux fois trop longue vient sans doute de là : vérifier que le nombre affiché augmente de un à
chaque passage, et changer au besoin la distance ou le sens de l'aimant. L'exactitude de la mesure reste à vérifier : les trois
décimales affichées ne la garantissent pas.

Matériel : la carte, le module Magnet Sensor du kit Jacdac A de KittenBot, branché sur le connecteur
Jacdac de la carte, un aimant, un fil, une masse et un support.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.86.1 ou plus récent, à jour : `mip` installe la bibliothèque de la
dernière release, compilée pour le firmware de cette release (sinon message J03, plus lent).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()

from jacdac import MagnetSensor  # noqa: E402
from releve import Recorder  # noqa: E402

PERIODES = 10  # périodes par série
PASSAGES = 2 * PERIODES + 1  # toujours un nombre entier de périodes
ABSENCE_MS = 5000  # sans passage pendant cette durée, la série est annulée
ECART_MAX = 1.2  # entre deux allers-retours qui se suivent ; au-delà, un passage est faux
PAUSE_MS = 2

releve = Recorder('PENDULE', 'essai;passages;periode_s', ecran)
capteur = MagnetSensor()
capteur.is_connected()  # cherche le module (0,6 s) avant le premier appui sur A


def periode(premier, dernier, passages):
    """La période en secondes, entre deux instants en ms (`passages` les compte tous les deux)."""
    return 2 * ticks_diff(dernier, premier) / (passages - 1) / 1000


def reguliers(instants, passages):
    """Compare les deux derniers allers-retours ; faux si un passage manque ou compte double.

    Un aller-retour (deux passages plus tôt) dure une période, où que soit l'aimant.
    """
    if passages < 4:
        return True
    a = ticks_diff(instants[passages - 1], instants[passages - 3])
    b = ticks_diff(instants[passages - 2], instants[passages - 4])
    return max(a, b) <= ECART_MAX * min(a, b)


def afficher(valeur, detail, action, unite=None):
    """Une page de l'écran (14 caractères au plus par ligne)."""
    ecran.clear()
    ecran.title('Pendule')
    ecran.value(valeur, unit=unite)
    ecran.subtitle(detail, action)
    ecran.show()


def afficher_compte(passages):
    afficher(f'{passages}/{PASSAGES}', 'passages', 'A : arrêter')


def abandonner(message):
    print(message)
    afficher('--', message, 'A : démarrer')


def attendre_capteur():
    """Attend le module Jacdac ; rend False si A arrête la série."""
    afficher('--', 'Capteur absent', 'A : arrêter')
    while not capteur.is_connected():
        if boutons.was_pressed('A'):
            return False
        sleep_ms(PAUSE_MS * 10)
    return True


def compter():
    """Compte les passages ; rend les instants du premier et du dernier, ou None si abandon."""
    instants = [0] * PASSAGES
    passages = 0
    afficher_compte(passages)
    capteur.was_detected()  # oublie un passage d'avant, ou arrivé pendant l'affichage
    while passages < PASSAGES:
        if boutons.was_pressed('A'):
            return abandonner('Série arrêtée')
        if not capteur.is_connected():
            if not attendre_capteur():
                return abandonner('Série arrêtée')
            passages = 0
            afficher_compte(passages)
            capteur.was_detected()
        elif capteur.was_detected():
            instants[passages] = ticks_ms()
            passages += 1
            if not reguliers(instants, passages):
                return abandonner('Passage manqué')
            # L'affichage peut durer plus que le temps jusqu'au passage suivant, si l'aimant est
            # loin du point le plus bas. Seuls le premier et le dernier instant comptent : ne rien
            # dessiner juste avant le dernier.
            if passages != PASSAGES - 1:
                afficher_compte(passages)
        elif passages and ticks_diff(ticks_ms(), instants[passages - 1]) >= ABSENCE_MS:
            return abandonner('Série annulée')
        sleep_ms(PAUSE_MS)
    return instants[0], instants[-1]


essai = 1
boutons.was_pressed('A')
afficher('--', 'Lâcher, puis', 'A : démarrer')
while True:
    if boutons.was_pressed('A'):
        instants = compter()
        if instants:
            texte = f'{periode(instants[0], instants[1], PASSAGES):.3f}'
            ecrit = releve.record(essai, PASSAGES, texte)
            boutons.was_pressed('A')  # un appui pendant l'écriture ne relance pas de série
            if ecrit:
                detail = f'essai {essai}'
            else:
                detail = 'fichier plein' if releve.full else 'sans fichier'
            afficher(texte, detail, 'A : démarrer', 's')
            essai += 1
    sleep_ms(PAUSE_MS * 10)
