"""ExAO : arroser une plante sans la noyer, avec une régulation tout ou rien.

D'après la fiche Automatiser l'arrosage d'une plante du projet The Dexter Lab (Wiki@LAB), CC BY-SA 4.0.

Le module Moisture Sensor mesure l'humidité du sol toutes les 2 secondes. Sous le seuil bas, confirmé
par 5 mesures de suite, le module Relay met la pompe en marche 3 secondes : c'est une dose. Le programme
attend ensuite 2 minutes que l'eau se répartisse, puis juge à nouveau. Il s'arrête d'arroser au seuil
haut et ne recommence que sous le seuil bas.

A démarre la régulation, A la met en pause et arrête aussitôt la pompe. En pause seulement, la croix
déplace les deux seuils : haut et bas de 1 point, droite et gauche de 5 points. Un redémarrage remet
ceux du programme (SEUIL_BAS, ECART). L'écran montre l'humidité, puis les seuils en pause ou le nombre
de doses. Autres réglages : au début du programme.

Le « % » est une échelle du capteur, de sec (0) à mouillé (100), et non une teneur en eau. Avant de
choisir les seuils, relever la valeur dans la terre sèche, puis une heure après un bon arrosage.

La pompe s'arrête, et l'écran le dit :
- « Capteur absent » ou « Relais absent » : aucune dose ; la régulation reprend seule au rebranchement ;
- « Vérifier l'eau » : 3 doses sans que l'humidité monte de 1 point. Réservoir vide, tuyau débranché
  ou sonde sortie du pot : tout vérifier, puis appuyer sur A ;
- « Limite 24 h » : 12 doses en 24 heures ; la suite attend. Un redémarrage remet ce compte à zéro.
Le relais est ouvert au démarrage, en pause, après Ctrl-C et après une erreur du programme.

ATTENTION. Si la carte se bloque, s'éteint ou redémarre (bouton Reset) pendant une dose, plus rien ne
commande au relais de s'ouvrir : il peut rester fermé et la pompe vider le réservoir. Prendre un
réservoir dont toute l'eau peut couler sans dégât, et poser le pot dans un bac.

Eau et électricité : poser la carte, les modules et l'alimentation de la pompe au-dessus du réservoir et
loin de lui ; enfoncer la sonde dans la terre, jamais sa partie électronique. Placer la sortie du tuyau
plus haut que l'eau du réservoir, sinon l'eau peut continuer à couler, pompe arrêtée.

Matériel : le module Moisture Sensor (Climate Action Kit de Forward Education), les modules Relay et
Power (kit Jacdac B de KittenBot) avec le chargeur du Power, une petite pompe de 5 V et 1 A au plus et
sa propre alimentation. Le contact du relais ouvert au repos coupe un des deux fils de la pompe. Jamais
le secteur. Ne brancher sur la carte ni la pompe, ni la Breakout Board du Climate Action Kit.

Une ligne par minute (PERIODE_S), et une à chaque changement de la pompe, dans le fichier ARROSE.CSV du
disque USB de la carte et sur la console série : `temps_s;humidite_sol_pct;pompe;doses`. `temps_s` compte
depuis le premier appui sur A, pauses comprises ; `pompe` vaut 1 en marche ; `doses` est leur nombre
depuis le démarrage. Capteur absent : case vide. Rien ne s'écrit en pause. La puce de la carte ne garde
qu'un seul fichier : si un autre est là, l'écran le dit (B l'efface, A continue sans fichier). Après un
redémarrage, il faut appuyer sur A ; les lignes s'ajoutent à la suite, après une ligne vide. Pour
repartir d'un fichier vide, tenir B pendant le démarrage jusqu'au message « Effacement ». Pour voir le
fichier sur le lecteur STEAMI, appuyer sur A (pause), débrancher le câble USB, et la batterie, puis
rebrancher. Il est limité à 16 000 octets, soit au moins 14 heures : pour une semaine, mettre PERIODE_S
à 900. « fichier plein » ou « sans fichier » : la régulation continue, les lignes vont sur la console.

Bibliothèque : `jacdac`, qui n'est pas dans le firmware. L'installer une fois sur la carte, et
de nouveau après chaque flash du firmware (il efface `/flash`) :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.

Firmware STeaMi MicroPython et bibliothèque `jacdac` : version minimale à préciser à la publication
du pilote du Moisture Sensor.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote (toujours Ctrl-C d'abord).
"""

from time import sleep_ms, ticks_diff, ticks_ms

from micropython import kbd_intr
from steami import Buttons, Screen

ecran = Screen()
ecran.begin()

from jacdac import MoistureSensor, Relay, get_bus  # noqa: E402

relais = Relay()
relais.off()  # avant tout : un programme bloqué a pu le laisser fermé

from releve import Recorder  # noqa: E402

SEUIL_BAS = 15  # arroser au-dessous (en %)
ECART = 25  # seuil haut = seuil bas + écart
DOSE_S = 3  # durée d'une dose
ATTENTE_S = 120  # repos après une dose
CONFIRMATIONS = 5  # mesures de suite sous le seuil
DOSES_SANS_EFFET = 3  # puis arrêt
REMONTEE = 1  # hausse attendue, en points
DOSES_PAR_JOUR = 12  # au plus, sur 24 heures
PERIODE_S = 60  # une ligne du fichier par minute

DOSE_MAX_S = 10  # même si DOSE_S est plus grand
JOUR_MS = 24 * 3600 * 1000
MESURE_MS = 2000
COUPURE_MS = 3000  # essais pour ouvrir le relais
PAUSE_MS = 20
CLASSE_RELAIS = 0x183FE656
CROIX = (('UP', 1), ('DOWN', -1), ('RIGHT', 5), ('LEFT', -5))


class Regulation:
    """Décide des doses ; ne touche ni au relais ni à l'écran."""

    def __init__(self):
        self.bas = SEUIL_BAS
        self.doses = 0
        self.recentes = []  # instants des doses des dernières 24 heures
        self.attente = 0  # pas de jugement avant cet instant
        self.reprendre()

    def reprendre(self):
        self.arrose = False  # entre la première dose et le seuil haut
        self.vues = 0  # mesures de suite sous le seuil
        self.repere = 0  # humidité avant les doses sans effet
        self.sans_effet = 0
        self.a_verifier = False  # une dose attend son jugement
        self.alarme = False
        self.limite = False

    def juger(self, humidite, temps_ms):
        """Vrai s'il faut une dose maintenant."""
        self.limite = False
        if self.alarme or temps_ms < self.attente:
            return False
        if not humidite < self.bas + (ECART if self.arrose else 0):  # vrai aussi pour nan
            self.vues = 0
            if humidite == humidite and self.arrose:
                self.reprendre()  # seuil haut atteint
            return False
        self.vues += 1
        if self.vues < CONFIRMATIONS:
            return False
        if self.a_verifier:
            self.a_verifier = False
            if humidite >= self.repere + REMONTEE:
                self.sans_effet = 0
            else:
                self.repere = min(self.repere, humidite)
                self.sans_effet += 1
                self.alarme = self.sans_effet >= DOSES_SANS_EFFET
                if self.alarme:
                    return False
        self.arrose = True
        while self.recentes and temps_ms - self.recentes[0] >= JOUR_MS:
            self.recentes.pop(0)
        self.limite = len(self.recentes) >= DOSES_PAR_JOUR
        return not self.limite

    def compter(self, humidite, temps_ms):
        """Une dose commence."""
        self.doses += 1
        self.recentes.append(temps_ms)
        self.vues = 0
        self.a_verifier = True
        if not self.sans_effet:
            self.repere = humidite


def couper():
    """Ouvre le relais ; vrai quand le module a répondu qu'il est ouvert."""
    debut = ticks_ms()
    while relais.is_connected():
        relais.off()
        for module in get_bus().devices():
            if module.id.hex() == relais.device_id():
                actif = get_bus().get(module, module.index_of(CLASSE_RELAIS), 0x01)
                if actif and not actif[0]:
                    return True
        if ticks_diff(ticks_ms(), debut) >= COUPURE_MS:
            break
        sleep_ms(PAUSE_MS)
    return False  # débranché, il n'est plus alimenté


def avancer():
    """Met à jour le temps, compté depuis le premier appui sur A."""
    global temps_ms, avant
    maintenant = ticks_ms()
    if commence:
        temps_ms += ticks_diff(maintenant, avant)
    avant = maintenant


def ecrire(pompe):
    """Une ligne du fichier ; case vide sans capteur."""
    texte = f'{humidite:.1f}' if humidite == humidite else ''
    releve.record(temps_ms // 1000, texte, pompe, regulation.doses)


def arroser():
    """Une dose. Pompe en marche : ni écriture, ni écran, ni mesure, qui retarderaient l'arrêt."""
    global coupe, marche, humidite
    regulation.compter(humidite, temps_ms)
    ecrire(1)
    afficher(True)
    arret = boutons.was_pressed('A')  # appui pendant l'écriture
    if not arret:
        coupe = False
        debut = ticks_ms()
        relais.on()
        while not arret and ticks_diff(ticks_ms(), debut) < min(DOSE_S, DOSE_MAX_S) * 1000:
            sleep_ms(PAUSE_MS)
            arret = boutons.was_pressed('A')
        coupe = couper()
    avancer()
    regulation.attente = temps_ms + ATTENTE_S * 1000
    humidite = capteur.moisture()
    ecrire(0)
    if arret:
        marche = False


def afficher(pompe=False):
    """Redessine l'écran, seulement si quelque chose a changé."""
    global page
    alarme = marche and regulation.alarme
    if pompe:
        etat = 'Pompe : marche'
    elif humidite != humidite:
        etat = 'Capteur absent'
    elif not coupe:
        etat = 'Relais absent'
    elif not marche:
        etat = f'{regulation.bas} à {regulation.bas + ECART} %'
    elif alarme:
        etat = "Vérifier l'eau"
    elif regulation.limite:
        etat = 'Limite 24 h'
    else:
        etat = f'Doses : {regulation.doses}'
    details = [etat]
    if not releve.ready:
        details.append('fichier plein' if releve.full else 'sans fichier')
    details.append('A : reprendre' if alarme else 'A : arrêter' if marche else 'A : démarrer')
    valeur = f'{humidite:.1f}' if humidite == humidite else '--'
    nouvelle = ('Arrêt' if alarme else 'Arrosage', valeur, details)
    if nouvelle == page:
        return
    page = nouvelle
    ecran.clear()
    ecran.title(nouvelle[0])
    ecran.value(valeur, unit=None if valeur == '--' else '%')
    ecran.subtitle(*details)
    ecran.show()


try:
    coupe = couper()  # faux tant que l'ouverture du relais n'est pas confirmée
    releve = Recorder('ARROSE', 'temps_s;humidite_sol_pct;pompe;doses', ecran)
    # Créé après `Recorder`, qui a son propre `Buttons`.
    boutons = Buttons()
    boutons.begin()
    for bouton in ('A', 'UP', 'DOWN', 'LEFT', 'RIGHT'):
        boutons.was_pressed(bouton)  # un appui pendant le démarrage ne compte pas
    capteur = MoistureSensor()
    regulation = Regulation()
    page = None
    marche = commence = False
    temps_ms = echeance = 0
    avant = mesure = ticks_ms()
    humidite = capteur.moisture()
    afficher()

    while True:
        avancer()
        appui = boutons.was_pressed('A')
        pas = sum([valeur for bouton, valeur in CROIX if boutons.was_pressed(bouton)])
        if appui:
            if marche and not regulation.alarme:
                marche = False
            else:
                if not marche:
                    echeance = temps_ms
                marche = commence = True
                regulation.reprendre()
        elif pas and not marche:
            regulation.bas = max(1, min(100 - ECART, regulation.bas + pas))

        if appui or pas or ticks_diff(ticks_ms(), mesure) >= MESURE_MS:
            mesure = ticks_ms()
            coupe = couper()  # à chaque mesure : un relais rebranché ou relancé est vu ici
            humidite = capteur.moisture()
            if marche:
                if temps_ms >= echeance:
                    echeance = (temps_ms // (PERIODE_S * 1000) + 1) * PERIODE_S * 1000
                    releve.retry()  # écriture refusée : un essai par période
                    ecrire(0)
                    avancer()
                if coupe and regulation.juger(humidite, temps_ms):
                    arroser()
            afficher()
        sleep_ms(PAUSE_MS)
finally:
    kbd_intr(-1)  # un second Ctrl-C ne doit pas empêcher l'arrêt de la pompe
    couper()
    kbd_intr(3)
