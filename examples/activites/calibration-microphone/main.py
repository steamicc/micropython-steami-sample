"""Activité « Calibrer le microphone » : un sonomètre comme référence.

Le programme affiche le niveau sonore estimé par le microphone, en dB SPL, toutes les 200 ms.
Un sonomètre (une application de téléphone suffit) donne la référence. Après un appui sur
MENU, le programme fait la moyenne du niveau pendant 5 secondes ; A et B règlent ensuite la
valeur lue sur le sonomètre (pas de 1 dB), MENU la valide. Le programme affiche l'écart (écart
= mesure - référence), puis le niveau corrigé en continu (niveau corrigé = mesure - écart).
MENU recommence la mesure.

La source sonore compte beaucoup. Jouer sur un haut-parleur un bruit filtré sur un tiers
d'octave autour de 1 kHz (un générateur de bruit en ligne en produit) : un sonomètre de
téléphone mesure souvent en dB(A), et la pondération A change ce son de moins de 1 dB. Éviter
un son pur : les réflexions de la salle changent son niveau de plusieurs dB à quelques
centimètres près. Le son doit dépasser d'au moins 15 dB le bruit de la salle, et le téléphone
doit être tout contre le microphone de la carte. Garder le même son pendant la mesure.

Les niveaux sont des estimations, sans étalonnage : ils viennent de la sensibilité de la fiche
technique du microphone. Au lycée : une échelle en décibels est logarithmique ; 6 dB de plus,
c'est une pression acoustique deux fois plus grande, et un écart en dB revient à multiplier la
pression par un facteur.

Le programme retire du niveau la calibration que la carte a peut-être enregistrée (clé `mi` de
la zone de configuration, que la couche `steami` applique d'elle-même) : il dit au démarrage si
elle existe, et mesure le microphone seul. Il ne modifie rien sur la carte. Pour enregistrer
une calibration, l'outil `calibrate_microphone.py` de micropython-steami-lib le fait.

Matériel : le microphone PDM IMP34DT05 et l'écran de la carte, sur toutes les révisions ; un
sonomètre et un haut-parleur.

Firmware STeaMi MicroPython v0.63.3 ou plus récent. Créer l'écran avant le microphone : les
tampons du microphone morcelleraient la RAM dont l'image de l'écran a besoin.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from calibration import ask_value, mean, number
from show_lines import show_lines
from steami import Buttons, Microphone, Screen, Steami

FENETRE_MS = 200  # un niveau par fenêtre, comme un sonomètre
DUREE_MS = 5000  # durée de la moyenne
PAS_DB = 1  # pas de réglage de la référence

# L'écran en premier : son image demande un gros bloc de RAM.
ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()


def afficher(lignes):
    ecran.clear()
    show_lines(ecran, lignes)
    ecran.show()


micro = Microphone()
if not micro.begin():
    print('Pas de microphone :', micro.error())
    afficher(['Pas de', 'microphone'])
    while True:
        sleep_ms(1000)
micro.set_window(FENETRE_MS)

config = Steami.config()
enregistree = config.get_microphone_calibration() if config is not None else None
if enregistree is None:
    decalage_enregistre = 0.0
    print("Aucune calibration du microphone n'est enregistrée sur la carte.")
else:
    decalage_enregistre = enregistree['offset']
    print('Calibration enregistrée sur la carte : {:+.1f} dB.'.format(decalage_enregistre))
    print('Ce programme la retire : il mesure le microphone seul.')
    afficher(['Calibration', 'enregistrée', 'non appliquée'])
    sleep_ms(2000)


def lire():
    """Niveau du microphone seul, en dB SPL (estimation), ou nan."""
    return micro.read() - decalage_enregistre


def moyenne_5_s():
    niveaux = []
    debut = ticks_ms()
    while ticks_diff(ticks_ms(), debut) < DUREE_MS:
        if micro.level_ready():
            niveaux.append(lire())
        sleep_ms(10)
    return mean(niveaux)


ecart = None
afficher(['Microphone', 'MENU : mesurer'])
print('Jouer le son de référence, puis appuyer sur MENU.')

while True:
    if boutons.was_pressed('MENU'):
        afficher(['Mesure 5 s', 'garder le son'])
        moyenne = moyenne_5_s()
        if moyenne != moyenne:  # nan
            print('Aucun niveau mesuré : rien à comparer.')
            afficher(['Aucun niveau', 'mesure'])
            sleep_ms(2000)
            continue
        print('Mesure moyenne : {:.1f} dB SPL'.format(moyenne))
        reference = ask_value(ecran, boutons, 'Sonomètre', round(moyenne), PAS_DB, 'dB', 0)
        ecart = moyenne - reference
        print(
            'Mesure {:.1f} dB, référence {} dB : écart = {} dB.'.format(
                moyenne, reference, number(ecart, 1, True)
            )
        )
        afficher(['Écart (dB)', number(ecart, 1, True)])
        sleep_ms(3000)

    if micro.level_ready():
        niveau = lire()
        if niveau == niveau:  # faux pour nan
            if ecart is None:
                afficher(['Mesure (dB)', '{:.1f}'.format(niveau), 'MENU : mesurer'])
            else:
                afficher(
                    [
                        'Mesure {:.1f}'.format(niveau),
                        'Corrigé (dB)',
                        '{:.1f}'.format(niveau - ecart),
                        'MENU : refaire',
                    ]
                )
    sleep_ms(10)
