"""ExAO : relever le niveau sonore d'un lieu pendant des heures, ou comparer plusieurs lieux.

D'après la fiche Mesurer le bruit dans la classe et la fiche Cartographier le son du quartier du projet SteamCity (Wiki@LAB), CC BY-SA 4.0.

« Où et quand y a-t-il du bruit ? » Le microphone mesure le niveau de chaque seconde. Toutes les
5 minutes, le programme écrit une ligne : le niveau moyen et la seconde la plus forte. Aucun son
n'est enregistré, seulement ces deux nombres.

Le bouton A démarre le relevé, puis le met en pause et le reprend. Le bouton B passe au lieu
suivant (1, 2, 3...) et recommence une période entière : une ligne ne mélange jamais deux lieux.
Noter sur papier l'heure du départ et ce que chaque numéro désigne. La période interrompue par A ou
par B n'est pas enregistrée.

Pour changer de lieu, si la carte reste alimentée : A (pause), déplacer la carte, B, puis A. S'il
faut la débrancher : A (pause), attendre qu'il n'y ait plus de ligne en attente, débrancher, déplacer.
Au rallumage, l'écran affiche « Reprise » et un décompte de 30 secondes : appuyer seulement sur B, le
relevé part seul dans le nouveau lieu à la fin du décompte. Un appui sur A arrêterait ce départ ; il
faudrait alors appuyer encore sur A pour démarrer.

L'écran montre le numéro du lieu, le niveau de la dernière seconde, la durée du relevé, et les
lignes en attente quand le disque refuse une écriture. « micro muet » : le microphone ne répond
pas, un nouvel essai a lieu toutes les 5 secondes. Une ligne garde ses deux cases vides quand moins
de la moitié de la période a été mesurée ; au-dessus, le niveau vient des seules secondes mesurées.
« Non enregistré » : pas de disque, ou choix « sans fichier » ; les mesures vont seulement sur la console.

Fichier du disque USB, BRUIT.CSV : `temps_s;reprise;lieu;niveau_db;max_db`. `temps_s` compte les
secondes depuis le départ, pauses comprises. Chaque départ (A, B pendant le relevé, reprise après
une coupure) écrit aussitôt une ligne sans niveau : elle marque le départ et le numéro du lieu.
`niveau_db` est la moyenne de l'énergie du son : 60 dB puis 80 dB, autant de temps, donnent 77 dB et
non 70. Pour réunir plusieurs lignes, faire la même moyenne, pas celle des dB.

Après une coupure de courant, le relevé continue seul au bout de 30 secondes, dans le lieu de la
dernière ligne du fichier, et `reprise` augmente de 1. Un changement de lieu fait en pause est oublié
si le courant est coupé avant l'appui sur A : vérifier le numéro pendant le décompte, B le corrige. A
pendant ce décompte : attendre, jusqu'au prochain appui sur A. La durée de la coupure n'est pas
comptée : noter l'heure de la reprise.

Durée : le fichier est limité à 16 000 octets, soit environ 60 heures à une ligne toutes les 5
minutes. `PERIODE_S` se règle en tête du programme : 10 pour des mesures courtes en plusieurs lieux
(2 heures environ en tout). Ensuite l'écran garde « Fichier plein » : copier le fichier, puis tenir B
pendant le démarrage, jusqu'au message « Effacement », pour repartir d'un fichier vide.

Pour lire le fichier : A (pause), attendre qu'il n'y ait plus de ligne en attente, débrancher le
câble USB, et aussi la batterie si elle est branchée, puis rebrancher (le bouton Reset ne suffit pas).
Le fichier est sur le lecteur STEAMI. Appuyer sur A pendant le décompte pour que rien ne s'ajoute.
La puce de la carte ne garde qu'un seul fichier, partagé avec les autres programmes : si un autre
fichier est là, l'écran le dit (B l'efface, A continue sans fichier).

Exactitude : des dB estimés, sans étalonnage. Comparer des lieux ou des moments mesurés avec la
même carte ; ne pas comparer à un seuil réglementaire, qui se mesure en dB(A) avec un sonomètre. Le
son qui arrive pendant l'écriture d'une ligne (1 à 2 secondes) n'est compté qu'en partie.

Matériel : la carte seule (microphone, écran, boutons A et B, disque USB), sur toutes les
révisions, et une alimentation par USB pour un long relevé.

Firmware STeaMi MicroPython v0.86.1 ou plus récent : avec une version plus ancienne, effacer un fichier
presque plein avec B peut bloquer la carte (plus aucun capteur ne répond).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Pour un relevé qui reprend seul après
une coupure, copier les trois fichiers sur la carte : `mpremote cp main.py releve.py suivi.py :`.
"""

from math import log10
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Microphone, Screen

PERIODE_S = 300  # une ligne toutes les 5 minutes ; 10 pour des mesures courtes
FENETRE_MS = 1000  # un niveau par seconde
MUET_MS = 5000  # sans niveau depuis ce temps : micro muet, nouvel essai
RAFRAICHIR_MS = 1000
PAUSE_MS = 20
NAN = float('nan')

# L'écran, puis le microphone : ils demandent les plus gros blocs de mémoire.
ecran = Screen()
ecran.begin()
micro = Microphone()
micro.set_window(FENETRE_MS)
muet = not micro.begin()

from suivi import LongRecorder  # noqa: E402

suivi = LongRecorder('BRUIT', 'lieu;niveau_db;max_db', ecran, PERIODE_S)
boutons = suivi.buttons
lieu = int(suivi.last[0]) if suivi.last else 1

niveau = NAN  # de la dernière seconde
energie = 0.0  # somme des énergies de la période
fenetres = 0  # nombre de secondes mesurées dans la période
le_plus_fort = NAN
entendu = ticks_ms()  # dernier niveau reçu, ou dernier essai

parti = False  # le relevé a déjà démarré
en_marche = False
page = None
dessin = 0


def ecouter():
    """Ajoute le niveau de la dernière seconde, s'il est prêt ; relance un micro muet."""
    global niveau, energie, fenetres, le_plus_fort, entendu, muet
    if micro.level_ready():
        entendu = ticks_ms()
        db = micro.read()
        if db != db:  # nan
            return
        niveau = db
        muet = False
        energie += 10 ** (db / 10)
        fenetres += 1
        if not le_plus_fort >= db:  # vrai aussi quand le maximum est encore nan
            le_plus_fort = db
    elif ticks_diff(ticks_ms(), entendu) >= MUET_MS:
        muet = True
        micro.begin()
        micro.read()  # relance un micro qui s'est arrêté ; ce niveau n'est pas compté
        entendu = ticks_ms()


def nouvelle_periode():
    global energie, fenetres, le_plus_fort
    energie = 0.0
    fenetres = 0
    le_plus_fort = NAN


def ecrire_depart():
    """Une ligne sans niveau, puis une période entière, sans aucun son d'avant."""
    suivi.restart_period()
    suivi.record(lieu, NAN, NAN)
    micro.set_window(FENETRE_MS)  # jette la seconde commencée avant
    micro.read()  # et celle déjà finie
    nouvelle_periode()


def ecrire_niveau():
    if 2 * fenetres * FENETRE_MS < PERIODE_S * 1000:  # moins de la moitié : cases vides
        suivi.record(lieu, NAN, NAN)
    else:
        moyenne = 10 * log10(energie / fenetres)
        suivi.record(lieu, '{:.1f}'.format(moyenne), '{:.1f}'.format(le_plus_fort))
    nouvelle_periode()


def duree():
    """La durée du relevé, en 8 caractères au plus."""
    minutes = suivi.time_s // 60
    if minutes >= 60:
        return '{} h {:02d}'.format(minutes // 60, minutes % 60)
    if minutes:
        return '{} min'.format(minutes)
    return '{} s'.format(suivi.time_s)


def etat():
    if suivi.resume_in:
        return 'Reprise : {} s'.format(suivi.resume_in)
    if en_marche:
        return duree()
    return 'Pause ' + duree() if parti else 'A : démarrer'


def fichier():
    """Ce qu'il faut savoir du fichier (14 caractères au plus)."""
    if not suivi.ready:
        return 'Non enregistré'
    if suivi.resume_in:
        return 'A : attendre'
    if suivi.waiting:
        return '{} en attente'.format(suivi.waiting)
    if suivi.lost:
        return '{} perdue{}'.format(suivi.lost, 's' if suivi.lost > 1 else '')
    return ''


def afficher():
    """Redessine quand quelque chose change, et chaque seconde."""
    global page, dessin
    if muet or niveau != niveau:
        valeur, unite = '--', 'micro muet' if muet else 'dB'
    else:
        valeur, unite = '{:.0f}'.format(niveau), 'dB'
    nouvelle = ('Lieu {}'.format(lieu), valeur, unite, etat(), fichier())
    if nouvelle == page and ticks_diff(ticks_ms(), dessin) < RAFRAICHIR_MS:
        return
    page = nouvelle
    dessin = ticks_ms()
    ecran.clear()
    ecran.title(page[0])
    ecran.value(valeur, unit=unite)
    ecran.subtitle(page[3], page[4])
    ecran.show()


try:
    while True:
        a_ecrire = suivi.update()
        if suivi.full:
            sleep_ms(PAUSE_MS)
            continue  # ne rien dessiner : l'écran garde « Fichier plein »
        ecouter()
        depart = suivi.running and not en_marche
        en_marche = suivi.running
        if boutons.was_pressed('B'):
            lieu += 1
            depart = en_marche
        if depart:
            parti = True
            ecrire_depart()
        elif a_ecrire:
            ecrire_niveau()
        if not suivi.full:
            afficher()
        sleep_ms(PAUSE_MS)
finally:
    micro.end()
