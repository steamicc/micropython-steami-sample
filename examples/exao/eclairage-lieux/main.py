"""ExAO : comparer la lumière reçue dans plusieurs lieux avec un module Light Sensor.

Inspiré de la fiche Concevoir un éclairage urbain intelligent du projet SteamCity (Wiki@LAB), CC BY-SA 4.0. Cette fiche propose d'étudier l'éclairage d'un territoire ; la façon de mesurer est propre à ce programme.

« Quels lieux reçoivent le plus et le moins de lumière ? » L'écran montre le numéro du lieu et la
lumière reçue par le module, en pourcentage, deux fois par seconde. Le bouton A fait un relevé, le
bouton B passe au lieu suivant (1, 2, 3...). Noter sur papier ce que chaque numéro désigne : la carte
ne connaît que les numéros. B ne revient pas en arrière : après un appui de trop, noter le numéro affiché.

Un relevé dure trois secondes : une seconde pour retirer la main et s'écarter (« Ne pas bouger »),
puis 15 lectures en deux secondes environ. Le programme les range de la plus petite à la plus grande et garde
celle du milieu, la **médiane**. Un bref éclair ou une ombre qui passe ne touche que quelques lectures :
elles se retrouvent au bout de la rangée, et celle du milieu ne change presque pas. Une moyenne, elle,
serait tirée vers l'éclair. Si la lumière change pendant plus de la moitié des lectures, la médiane change
aussi : c'est alors l'éclairage du lieu qui a changé, et il faut refaire le relevé.

Le résultat reste affiché 8 secondes : « noté » quand il est dans le fichier, « non enregistré »
sinon (le recopier sur papier). Un appui sur B pendant le relevé compte juste après lui. Un appui sur A
pendant le relevé est ignoré.

Chaque relevé est écrit dans le fichier du disque USB de la carte, ECLAIRE.CSV, et sur la console
série : `releve;lieu;lumiere_pct`. `releve` augmente de 1 à chaque relevé, dans tous les lieux ; un numéro
qui manque est un relevé dont l'écriture a échoué. La valeur est écrite comme à l'écran : quatre
décimales sous 1 %, deux sous 10 %, une au-delà. Ainsi, 0.0015, la plus petite valeur du module après 0,
ne devient pas 0.00. Un « 0 » veut dire : moins que ce que le module sait voir.

La carte peut être éteinte entre deux lieux, après « noté ». Au redémarrage, les numéros repartent de la
dernière ligne du fichier, après une ligne vide : si le lieu 4 est déjà mesuré, l'écran affiche encore
« Lieu 4 », et B passe au lieu 5. « Disque muet » : la dernière ligne ne peut pas être lue. Le programme
essaie encore, plutôt que de repartir de 1 dans un fichier qui contient déjà des relevés.

La puce de la carte ne garde qu'un seul fichier, partagé avec les autres programmes : si un autre fichier
est là, l'écran le dit (B l'efface, A continue sans fichier). Pour repartir d'un fichier vide, tenir le
bouton B pendant le démarrage jusqu'au message « Effacement ». Pour voir le fichier sur le lecteur
STEAMI, débrancher le câble USB, et aussi la batterie si elle est branchée, puis rebrancher (le bouton
Reset ne suffit pas). Le fichier est limité à 16 000 octets, soit plus de 1 000 relevés. L'écran indique
« fichier plein » ou « sans fichier » (pas de disque, écriture refusée, ou choix « sans fichier ») :
les relevés vont alors seulement à l'écran et sur la console. Après une écriture refusée, le relevé
suivant essaie de nouveau.

« pas de module » : le module est absent, débranché ou muet. Si plus de la moitié des lectures d'un relevé
manquent, rien n'est écrit et le numéro ne change pas. Le module rebranché est repris tout seul.

Ce que dit la mesure : le pourcentage est une fraction de la plus grande valeur que le module sait
donner. Ce ne sont pas des lux, et rien ici ne permet de dire qu'un lieu respecte une norme. Il sert à
comparer des lieux mesurés avec le même module, à la même hauteur, dans la même orientation et au même
moment de la journée. « saturé » : le module donne sa plus grande valeur, 100 %, et la lumière est
peut-être plus forte encore. La ligne est écrite, avec 100.0 : la lire « au moins 100 ». Un module ébloui
pourrait aussi se bloquer à une valeur plus basse, que le programme ne peut pas reconnaître.

L'écran de la carte éclaire : dans un lieu sombre, éloigner le module et tourner l'écran de l'autre côté.

Matériel : le module Light Sensor du kit Jacdac A de KittenBot, branché sur le connecteur Jacdac de la
carte, et une batterie pour se déplacer. Toutes les révisions de la carte conviennent.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython v0.86.1 ou plus récent, à jour : avec une version plus ancienne, effacer un
fichier presque plein avec B peut bloquer la carte (plus aucun capteur ne répond).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Pour se déplacer sans ordinateur, copier le programme
sur la carte (`mpremote cp main.py releve.py suivi.py :`) : il démarre alors avec elle.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen

# L'écran, puis Jacdac : ils demandent les plus gros blocs de mémoire.
ecran = Screen()
ecran.begin()

from jacdac import LightSensor  # noqa: E402
from releve import Recorder  # noqa: E402
from suivi import last_line  # noqa: E402

ENTETE = 'releve;lieu;lumiere_pct'
ATTENTE_MS = 1000  # le temps de retirer la main du bouton
LECTURES = 15  # par relevé
ECART_MS = 100  # entre deux lectures
RESULTAT_MS = 8000  # le résultat reste affiché
RESULTAT_MIN_MS = 1500  # même si un bouton a été appuyé pendant le relevé
AFFICHAGE_MS = 500
PAUSE_MS = 20
DISQUE_MUET_MS = 10000  # `last_line()` abandonne après ce temps si le disque ne répond pas
NAN = float('nan')

page = None


def afficher(titre, valeur, unite, *details):
    """Redessine l'écran, seulement si quelque chose a changé."""
    global page
    nouvelle = (titre, valeur, unite, details)
    if nouvelle == page:
        return
    page = nouvelle
    ecran.clear()
    ecran.title(titre)
    ecran.value(valeur, unit=unite)
    ecran.subtitle(*details)
    ecran.show()


def texte(lumiere):
    """La lumière à l'écran et dans le fichier : 0,0015 % ne doit pas devenir 0,00."""
    if not lumiere:
        return '0'
    if lumiere < 1:
        return '{:.4f}'.format(lumiere)
    return ('{:.2f}' if lumiere < 10 else '{:.1f}').format(lumiere)


def derniere_ligne():
    """Les valeurs de la dernière ligne du fichier, ou None s'il n'y a pas encore de relevé."""
    while True:
        debut = ticks_ms()
        valeurs = last_line(ENTETE)
        if valeurs or ticks_diff(ticks_ms(), debut) < DISQUE_MUET_MS:
            return valeurs
        afficher('Disque muet', '...', None, 'nouvel essai')


def mesurer():
    """La médiane des lectures ; nan si plus de la moitié manquent."""
    sleep_ms(ATTENTE_MS)
    valeurs = []
    for _ in range(LECTURES):
        lumiere = capteur.light_level()
        if lumiere == lumiere:  # pas nan
            valeurs.append(lumiere)
        sleep_ms(ECART_MS)
    if 2 * len(valeurs) < LECTURES:
        return NAN
    valeurs.sort()
    return valeurs[len(valeurs) // 2]


def faire_releve():
    """Mesure, écrit une ligne et affiche le résultat."""
    global numero
    nom = 'Lieu {}'.format(lieu)
    afficher(nom, '...', None, 'Ne pas bouger')
    lumiere = mesurer()
    if lumiere != lumiere:
        afficher(nom, '--', 'pas de module', 'aucun relevé')
    else:
        numero += 1
        valeur = texte(lumiere)
        releve.retry()  # après une écriture refusée : un nouvel essai par relevé
        note = releve.record(numero, lieu, valeur)
        afficher(
            'Relevé {}'.format(numero),
            valeur,
            '% saturé' if valeur == '100.0' else '%',
            nom,
            'noté' if note else 'non enregistré',
        )
    sleep_ms(RESULTAT_MIN_MS)
    boutons.was_pressed('A')  # un appui pendant le relevé n'en demande pas un second


def afficher_direct():
    """La lumière du moment, et ce que font les boutons."""
    lumiere = capteur.light_level()
    valeur, unite = '--', 'pas de module'
    if lumiere == lumiere:
        valeur = texte(lumiere)
        unite = '% saturé' if valeur == '100.0' else '%'
    if releve.full:
        suite = 'fichier plein'
    elif not releve.ready:
        suite = 'sans fichier'
    else:
        suite = 'B : lieu {}'.format(lieu + 1)
    # Sur 128 px (V1a, V1b), la ligne ne tient plus à partir du millième relevé.
    court = numero >= 999 and ecran.width < 200
    suivant = ('A : rel. {}' if court else 'A : relevé {}').format(numero + 1)
    afficher('Lieu {}'.format(lieu), valeur, unite, suivant, suite)


capteur = LightSensor()
capteur.light_level()  # la recherche du module (0,6 s) se fait ici
releve = Recorder('ECLAIRE', ENTETE, ecran)
numero, lieu = 0, 1
if releve.ready or releve.full:
    afficher('Éclairage', '...', None, 'Lecture', 'du fichier')
    derniere = derniere_ligne()
    if derniere:
        numero, lieu = int(derniere[0]), int(derniere[1])

# Créé après `Recorder`, qui a son propre `Buttons` : seul le dernier appelé reçoit les appuis.
boutons = Buttons()
boutons.begin()
boutons.was_pressed('A')  # la première lecture ne compte pas : la faire ici

afficher_direct()
dessin = ticks_ms()  # dernière page
attente = AFFICHAGE_MS  # durée de cette page

while True:
    suivant = boutons.was_pressed('B')
    if suivant:
        lieu += 1
    elif boutons.was_pressed('A'):
        faire_releve()
        dessin = ticks_ms()
        attente = RESULTAT_MS - RESULTAT_MIN_MS
    if suivant or ticks_diff(ticks_ms(), dessin) >= attente:
        afficher_direct()
        dessin = ticks_ms()
        attente = AFFICHAGE_MS
    sleep_ms(PAUSE_MS)
