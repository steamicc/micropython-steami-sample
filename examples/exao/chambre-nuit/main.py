"""ExAO : suivre la lumière, le bruit, la température et l'humidité d'une chambre pendant la nuit.

D'après la fiche Étudier la lumière et le sommeil du projet SteamCity (Wiki@LAB), CC BY-SA 4.0.

« Que se passe-t-il dans une chambre pendant la nuit ? » Toutes les 2 minutes, le programme écrit
une ligne : la lumière moyenne, le niveau sonore moyen, la seconde la plus forte, la température et
l'humidité de l'air. **Aucun son n'est enregistré**, seulement ces nombres. Demander l'autorisation des
parents avant le relevé, et le présenter à toutes les personnes qui dorment dans la chambre.

Tenir aussi un **journal de sommeil sur papier** : heure du départ, du coucher, de l'extinction de la
lampe, des réveils et du lever. C'est lui qui donne un sens aux courbes : la carte mesure la chambre, pas
le sommeil.

Installation : poser la carte sur un meuble, **hors du lit**, avec un chargeur USB lui aussi hors du
lit, sans rien poser dessus. Même quand la page est noire, l'écran de la V1c reste un peu éclairé, et
une LED bleue s'allume à chaque écriture : placer un carton debout devant la carte, sans l'enfermer (elle
chaufferait davantage). Écarter le module de l'écran et de la LED, face à la pièce.

Allumer la carte une dizaine de minutes avant le départ : tant qu'elle n'est pas chaude, la température
est trop basse et l'humidité trop haute. Appuyer sur A pour démarrer. **30 secondes plus tard, la page
devient noire** et le relevé continue. Un appui sur A ou sur B la rallume pour 30 secondes, sans rien
changer au relevé. Page allumée, A met en pause, puis reprend ; B garde seulement la page allumée 30
secondes de plus. Pour mettre en pause pendant la nuit, il faut donc deux appuis sur A. Pendant une
pause, la page reste allumée. La période interrompue par une pause n'est pas enregistrée, et la reprise
commence une période entière.

L'écran montre la lumière, en pourcentage (jusqu'à 0,0015 %, la plus petite valeur du module ; 0 : rien de
mesuré), le niveau sonore de la dernière seconde, la température et la durée. Il signale : « pas de
module » (Light Sensor absent ou débranché), « Micro muet », « Capteur muet » (température ou humidité),
« Son, T° muets » (les deux à la fois), « 2 en attente » (lignes que le disque refuse, nouvel essai plus
tard), « 1 perdue » et « Non enregistré » (pas de disque, ou choix « sans fichier » : mesures sur la
console seulement). Une mesure qui manque laisse sa case vide, les autres continuent, et le module, une
fois rebranché, est repris tout seul. **Une panne ne rallume pas la page** : vérifier l'écran pendant les
30 premières secondes, puis le matin avec un appui.

Fichier du disque USB, CHAMBRE.CSV :
`temps_s;reprise;lumiere_pct;niveau_db;max_db;temperature_c;humidite_pct`. `temps_s` compte les secondes
depuis le départ, pauses comprises. Chaque départ écrit aussitôt une ligne sans niveau sonore.
`lumiere_pct` est la moyenne d'une lecture toutes les 5 secondes : une lampe allumée peu de temps donne une
petite valeur. `niveau_db` est la moyenne de l'énergie du son, vide quand moins de la moitié de la période
a été mesurée.

Après une coupure de courant, le relevé continue seul au bout de 30 secondes, et `reprise` augmente de
1. L'écran s'éclaire alors pendant une à deux minutes. La durée de la coupure n'est pas comptée : noter
l'heure de la reprise. A pendant ces 30 secondes arrête la reprise. La carte a pu refroidir : dans
l'exploitation, écarter les cinq premières lignes de chaque reprise (une dizaine de minutes), où la
température est trop basse et l'humidité trop haute. Si le fichier est plein, ou si le disque ne répond
pas au redémarrage, le relevé ne reprend pas et **l'écran reste allumé** jusqu'à ce qu'on intervienne.

Durée : le fichier est limité à 16 000 octets, soit au moins 14 heures. Une nuit, donc : copier le fichier
chaque matin, puis tenir B pendant le démarrage, jusqu'au message « Effacement », pour repartir d'un
fichier vide. Fichier plein, le relevé s'arrête, et la page le dit au premier appui.

Pour lire le fichier : appuyer sur A jusqu'à lire « A : reprendre » (inutile si la page dit « Fichier
plein »), attendre qu'il n'y ait plus de ligne en attente, débrancher le câble USB, et aussi la batterie
si elle est branchée, puis rebrancher à l'ordinateur (le bouton Reset ne suffit pas). Le fichier est sur
le lecteur STEAMI. Appuyer sur A pendant le décompte pour que rien ne s'ajoute. La puce de la carte ne
garde qu'un seul fichier, partagé avec les autres programmes : si un autre fichier est là, l'écran le dit
(B l'efface, A continue sans fichier).

Exactitude. Lumière : une fraction de la plus grande valeur du module, ni des lux ni une énergie ; elle
sert à comparer des moments d'une même nuit, module immobile. Son : des dB estimés, sans étalonnage, à ne
pas comparer à un seuil réglementaire ; le son qui arrive pendant l'écriture d'une ligne n'est compté
qu'en partie. Température : la carte chauffe, le programme retire ECART_C. 4,7 °C est un ordre de
grandeur mesuré sur V1c : le régler carte par carte avec un thermomètre posé à côté, carton en place, en
ajoutant à ECART_C la différence (température affichée moins celle du thermomètre). L'humidité est
recalculée à la température de l'air (formule de Magnus) et dépend donc aussi de ce réglage.

Matériel : la carte (microphone, capteurs de température et d'humidité, écran, boutons A et B, disque
USB), toutes révisions, et le module Light Sensor du kit Jacdac A de KittenBot, branché sur le
connecteur Jacdac.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et de nouveau
après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`. Sur V1a et V1b, installer de même
`lib/wsen-hids`, sinon l'écran affiche « Capteur muet ».

Firmware STeaMi MicroPython v0.86.1 ou plus récent : avec une version plus ancienne, effacer un fichier
presque plein avec B peut bloquer la carte (plus aucun capteur ne répond).

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Pour une nuit sans ordinateur, copier le programme
sur la carte (`mpremote cp main.py releve.py suivi.py :`) : il démarre alors avec elle, et reprend
seul après une coupure.
"""

from math import exp, log10
from time import sleep_ms, ticks_diff, ticks_ms

from steami import Chip, Humidity, Microphone, Screen, Steami, Temperature

PERIODE_S = 120  # une ligne toutes les 2 minutes
# Ce que la carte indique de plus que l'air, en °C : à régler carte par carte avec un thermomètre.
ECART_C = 4.7
ALLUMAGE_MS = 30000  # la page devient noire après ce temps
FENETRE_MS = 1000  # un niveau sonore par seconde
MUET_MS = 5000  # sans niveau depuis ce temps : micro muet, nouvel essai
LECTURE_MS = 5000  # lumière, température et humidité
PAUSE_MS = 20
NAN = float('nan')


class EcranDeNuit(Screen):
    """L'écran, que rien ne rallume pendant la veille : ni une panne, ni un message de `suivi.py`."""

    veille = False

    def show(self):
        if not self.veille:
            super().show()

    def eteindre(self):
        self.clear()
        self.show()
        self.veille = True


# L'écran, le microphone, puis Jacdac : ils demandent les plus gros blocs de mémoire.
ecran = EcranDeNuit()
ecran.begin()
micro = Microphone()
micro.set_window(FENETRE_MS)
muet = not micro.begin()

from jacdac import LightSensor  # noqa: E402

capteur = LightSensor()
capteur.light_level()  # cherche le module (0,6 s)

from suivi import LongRecorder  # noqa: E402

thermometre = Temperature()
hygrometre = Humidity()

niveau = NAN  # de la dernière seconde
energie = 0.0  # somme des énergies de la période
fenetres = 0  # nombre de secondes mesurées dans la période
le_plus_fort = NAN
entendu = ticks_ms()  # dernier niveau reçu, ou dernier essai

lumiere = temperature = humidite = NAN  # dernière lecture
somme_lumiere = 0.0
lectures = 0  # nombre de lectures du module dans la période

page = None


def retirer_etalonnage():
    """Remet le capteur sans correction : celle de la zone de configuration s'ajouterait à ECART_C."""
    if not thermometre.begin():
        return
    puce = thermometre.chip()
    if puce == Chip.BME280:
        pilote = Steami.bme280()
    elif puce == Chip.WSEN_HIDS:
        pilote = Steami.wsen_hids()
    else:
        pilote = Steami.wsen_pads()
    pilote.set_temp_offset(0.0)  # gain 1 aussi ; la zone de configuration n'est pas modifiée


def humidite_corrigee(lue, lue_c, air_c):
    """L'humidité relative à la température de l'air, pour une humidité lue à lue_c (Magnus)."""
    corrigee = lue * exp(17.625 * lue_c / (243.04 + lue_c) - 17.625 * air_c / (243.04 + air_c))
    return 100.0 if corrigee > 100 else corrigee  # nan reste nan


def lire():
    """Lit la lumière, la température et l'humidité ; nan pour ce qui ne répond pas."""
    global lumiere, somme_lumiere, lectures, temperature, humidite, lecture
    lecture = ticks_ms()
    lumiere = capteur.light_level()
    if lumiere == lumiere:
        somme_lumiere += lumiere
        lectures += 1
    lue_c = thermometre.read()
    temperature = lue_c - ECART_C
    humidite = humidite_corrigee(hygrometre.read(), lue_c, temperature)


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
    global energie, fenetres, le_plus_fort, somme_lumiere, lectures
    energie = somme_lumiere = 0.0
    fenetres = lectures = 0
    le_plus_fort = NAN


def ecrire():
    """Écrit une ligne, une case vide par mesure qui manque, et commence une période."""
    son, fort = NAN, NAN
    if fenetres and 2 * fenetres * FENETRE_MS >= PERIODE_S * 1000:  # au moins la moitié
        son, fort = 10 * log10(energie / fenetres), le_plus_fort
    suivi.record(
        '{:.4f}'.format(somme_lumiere / lectures if lectures else NAN),
        '{:.1f}'.format(son),
        '{:.1f}'.format(fort),
        '{:.1f}'.format(temperature),
        '{:.1f}'.format(humidite),
    )
    nouvelle_periode()


def ecrire_depart():
    """Une ligne sans niveau sonore, puis une période entière, sans rien d'avant."""
    suivi.restart_period()
    nouvelle_periode()
    lire()
    ecrire()
    micro.set_window(FENETRE_MS)  # jette la seconde commencée avant
    micro.read()  # et celle déjà finie
    nouvelle_periode()


def titre():
    """Le titre signale ce qui empêche d'écrire."""
    if not suivi.ready:
        return 'Non enregistré'
    if suivi.waiting:
        return '{} en attente'.format(suivi.waiting)
    if suivi.lost:
        return '{} perdue{}'.format(suivi.lost, 's' if suivi.lost > 1 else '')
    return 'Chambre'


def texte_lumiere():
    """Quatre décimales sous 1 % : 0,0015 % ne doit pas se lire 0."""
    if lumiere != lumiere:
        return '--'
    if not lumiere:
        return '0'
    return ('{:.4f}' if lumiere < 1 else '{:.1f}').format(lumiere)


def mesures():
    capteur_muet = temperature != temperature or humidite != humidite
    if muet:
        return 'Son, T° muets' if capteur_muet else 'Micro muet'
    if capteur_muet:
        return 'Capteur muet'
    son = '--' if niveau != niveau else '{:.0f}'.format(niveau)
    return '{} dB {:.1f} °C'.format(son, temperature)


def etat():
    if suivi.resume_in:
        return 'Reprise : {} s'.format(suivi.resume_in)
    if not suivi.running:
        return 'A : reprendre' if suivi.time_s else 'A : démarrer'
    minutes = suivi.time_s // 60
    if minutes < 60:
        return '{} min'.format(minutes)
    return '{} h {:02d} min'.format(minutes // 60, minutes % 60)


def afficher():
    """Redessine l'écran, seulement si quelque chose a changé."""
    global page
    valeur = texte_lumiere()
    unite = 'pas de module' if valeur == '--' else '%'
    nouvelle = (titre(), valeur, unite, mesures(), etat())
    if nouvelle == page:
        return
    page = nouvelle
    ecran.clear()
    ecran.title(page[0])
    ecran.value(valeur, unit=unite)
    ecran.subtitle(page[3], page[4])
    ecran.show()


def rallumer():
    global page
    if ecran.veille:
        ecran.veille = False
        page = None  # à redessiner


suivi = LongRecorder(
    'CHAMBRE', 'lumiere_pct;niveau_db;max_db;temperature_c;humidite_pct', ecran, PERIODE_S
)
boutons = suivi.buttons
parti = False  # le relevé a déjà démarré
en_marche = False
allume = ticks_ms()  # départ, ou dernier appui
retirer_etalonnage()
lire()

try:
    while True:
        # Avant `suivi.update()`, qui lit A pour la pause : `was_pressed()` ne rend un appui qu'une fois,
        # celui qui rallume la page est donc déjà pris. Un appui juste entre les deux lectures met en
        # pause ; la page se rallume alors, et le dit.
        appui = boutons.was_pressed('B')
        if ecran.veille or suivi.full:  # fichier plein : `suivi.update()` ne lit plus A
            appui = boutons.was_pressed('A') or appui
        if appui:
            allume = ticks_ms()
            rallumer()
        a_ecrire = suivi.update()

        if not suivi.full:
            ecouter()
            if ticks_diff(ticks_ms(), lecture) >= LECTURE_MS:
                lire()
            depart = suivi.running and not en_marche
            en_marche = suivi.running
            if depart:
                parti = True
                allume = ticks_ms()
                ecrire_depart()
            elif a_ecrire:
                ecrire()
            if a_ecrire or depart:
                page = None  # `record()` a pu afficher un message

        if not parti or not (suivi.running or suivi.full):  # avant le départ, ou en pause
            allume = ticks_ms()
            rallumer()
        elif not ecran.veille and ticks_diff(ticks_ms(), allume) >= ALLUMAGE_MS:
            ecran.eteindre()
        if not (suivi.full or ecran.veille):  # plein : l'écran garde « Fichier plein »
            afficher()
        sleep_ms(PAUSE_MS)
finally:
    micro.end()
