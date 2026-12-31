"""ExAO : arroser une plante sans la noyer, avec une régulation tout ou rien.

D'après la fiche Automatiser l'arrosage d'une plante du projet The Dexter Lab (Wiki@LAB), CC BY-SA 4.0.

Le module Moisture Sensor mesure l'humidité du sol toutes les 2 secondes. Après 5 mesures de suite sous
le seuil bas, le module Relay met la pompe en marche 3 secondes : c'est une dose. Le programme attend
10 minutes que l'eau se répartisse, puis juge à nouveau. Il s'arrête d'arroser au seuil haut et ne
recommence que sous le seuil bas.

A démarre la régulation, A la met en pause et arrête aussitôt la pompe. En pause seulement, la croix
déplace les deux seuils : haut et bas de 1 point, droite et gauche de 5 (jusqu'au redémarrage).

Le « % » est une échelle du capteur, de sec (0) à mouillé (100), et non une teneur en eau. Les réglages
au début du programme sont des valeurs de départ, non essayées. Pour les choisir : noter la valeur en
terre sèche, verser une dose, chronométrer jusqu'à ce que la valeur se stabilise (ATTENTE_S), noter la
hausse (REMONTEE : entre les variations d'une terre au repos et cette hausse).

La pompe s'arrête, et l'écran le dit :
- « Capteur absent » : aucune dose, reprise seule au rebranchement ;
- « Vérifier l'eau » : 3 doses sans que l'humidité monte de 2 points. Réservoir vide, tuyau débranché
  ou sonde sortie du pot : tout vérifier, puis appuyer sur A ;
- « Limite 24 h » : 12 doses en 24 heures ; la suite attend. Un redémarrage remet ce compte à zéro.
Le relais est ouvert au démarrage, en pause, après Ctrl-C et après une erreur du programme.

ATTENTION. Ne jamais laisser la pompe en service sans surveillance. Si le câble du relais se débranche,
ou si la carte se bloque, s'éteint ou redémarre pendant une dose, il peut rester fermé et la pompe vider
le réservoir. « Pompe à couper » : le relais ne confirme pas qu'il est ouvert ; couper tout de suite
l'alimentation de la pompe. Y prévoir un interrupteur, prendre un réservoir dont toute l'eau peut couler
sans dégât, et poser le pot dans un bac.

Eau et électricité : poser la carte, les modules et l'alimentation de la pompe au-dessus du réservoir et
loin de lui ; garder au sec l'électronique de la sonde. Placer la sortie du tuyau plus haut que l'eau du
réservoir, sinon l'eau peut couler pompe arrêtée.

Matériel : modules Moisture Sensor (Climate Action Kit), Relay et Power avec son chargeur (kit B de
KittenBot) ; petite pompe de 5 V avec une diode de roue libre et sa propre alimentation, nettement sous
1 A (maximum du contact) même au démarrage. Le contact coupe un des fils de la pompe ; vérifier qu'il est
ouvert au repos : le module annonce son état sans le garantir. Jamais le secteur. Ne brancher sur la
carte ni la pompe, ni la Breakout Board du Climate Action Kit.

Une ligne par minute (PERIODE_S) et deux par dose, dans ARROSE.CSV sur le disque USB et sur la console :
`temps_s;humidite_sol_pct;pompe;doses`. `temps_s` compte depuis le premier appui sur A, pauses comprises ;
`pompe` : 1 au début d'une dose, 0 relais ouvert, vide si ce n'est pas confirmé ; `doses` : nombre
depuis le démarrage. Capteur absent : case vide. Rien en pause. Après un redémarrage, appuyer sur A : la
suite s'ajoute ; B tenu au démarrage jusqu'à « Effacement » vide le fichier. Pour le voir sur le lecteur
STEAMI : A (pause), débrancher USB et batterie, rebrancher. Limite : 16 000 octets, au moins 14 heures.
Plein ou absent, la régulation continue.

Bibliothèque `jacdac`, à installer une fois, et après chaque flash du firmware :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.
Firmware STeaMi MicroPython v0.89.2 ou plus récent, et `jacdac` de la même version.

Lancer depuis ce dossier : `mpremote soft-reset mount . repl`, puis `import main`. Ctrl-C arrête le
programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from micropython import kbd_intr
from steami import Buttons, Screen

ecran = Screen()
ecran.begin()

from jacdac import Relay, get_bus  # noqa: E402

SEUIL_BAS = 15  # arroser au-dessous (en %)
ECART = 25  # seuil haut = seuil bas + écart
DOSE_S = 3  # durée d'une dose
ATTENTE_S = 600  # repos après une dose
CONFIRMATIONS = 5  # mesures de suite sous le seuil
DOSES_SANS_EFFET = 3  # puis arrêt
REMONTEE = 2  # hausse attendue, en points
DOSES_PAR_JOUR = 12  # au plus, sur 24 heures
PERIODE_S = 60  # une ligne du fichier par minute

DOSE_MAX_S = 10  # même si DOSE_S est plus grand
HEURE_MS = 3600 * 1000
MESURE_MS = 2000
COUPURE_MS = 3000  # essais pour ouvrir le relais
PAUSE_MS = 20
CLASSE_RELAIS = 0x183FE656
CROIX = (('UP', 1), ('DOWN', -1), ('RIGHT', 5), ('LEFT', -5))


class Regulation:
    """Décide des doses."""

    def __init__(self):
        self.ecart = max(1, min(99, ECART))
        self.bas = SEUIL_BAS
        self.deplacer(0)
        self.doses = 0
        self.recentes = []  # doses des dernières 24 heures
        self.attente = 0  # pas de jugement avant
        self.reprendre()

    def deplacer(self, pas):
        self.bas = max(1, min(100 - self.ecart, self.bas + pas))

    def reprendre(self):
        self.arrose = False  # jusqu'au seuil haut
        self.vues = []  # mesures de suite sous le seuil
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
        if not humidite < self.bas + (self.ecart if self.arrose else 0):  # vrai aussi pour nan
            self.vues = []
            if humidite == humidite and self.arrose:
                self.reprendre()  # seuil haut atteint
            return False
        self.vues = self.vues[1 - CONFIRMATIONS :] + [humidite]
        if len(self.vues) < CONFIRMATIONS:
            return False
        self.mediane = sorted(self.vues)[CONFIRMATIONS // 2]  # contre le bruit
        if self.a_verifier:
            self.a_verifier = False
            if self.mediane >= self.repere + REMONTEE:
                self.sans_effet = 0
            else:
                self.sans_effet += 1
                self.alarme = self.sans_effet >= DOSES_SANS_EFFET
        self.arrose = True
        while self.recentes and temps_ms - self.recentes[0] >= 24 * HEURE_MS:
            self.recentes.pop(0)
        self.limite = len(self.recentes) >= DOSES_PAR_JOUR
        return not (self.alarme or self.limite)

    def compter(self, temps_ms):
        """Une dose commence."""
        self.doses += 1
        self.recentes.append(temps_ms)
        self.vues = []
        self.a_verifier = True
        if not self.sans_effet or temps_ms - self.attente > HEURE_MS:  # le sol a séché depuis
            self.repere = self.mediane


def couper(insister=False):
    """Vrai si le relais répond qu'il est ouvert ; débranché, il peut rester fermé."""
    debut = ticks_ms()
    while insister or relais.is_connected():
        relais.off()
        for module in get_bus().devices():
            if module.id.hex() == relais.device_id():
                actif = get_bus().get(module, module.index_of(CLASSE_RELAIS), 0x01)
                if actif and not actif[0]:
                    return True
        if ticks_diff(ticks_ms(), debut) >= COUPURE_MS:
            break
        sleep_ms(PAUSE_MS)
    return False


def avancer():
    global temps_ms, avant
    maintenant = ticks_ms()
    if commence:
        temps_ms += ticks_diff(maintenant, avant)
    avant = maintenant


def ecrire(instant_ms, valeur, pompe):
    texte = f'{valeur:.1f}' if valeur == valeur else ''
    releve.record(instant_ms // 1000, texte, pompe, regulation.doses)


def arroser():
    """Une dose. Pompe en marche : ni écriture, ni écran, ni mesure, qui retarderaient l'arrêt."""
    global coupe, marche, humidite
    afficher(True)
    if boutons.was_pressed('A'):  # rien n'a coulé : dose non comptée
        marche = False
        return
    avancer()
    regulation.compter(temps_ms)
    depart, valeur = temps_ms, humidite
    coupe = arret = False
    debut = ticks_ms()
    relais.on()
    while not arret and ticks_diff(ticks_ms(), debut) < min(DOSE_S, DOSE_MAX_S) * 1000:
        sleep_ms(PAUSE_MS)
        arret = boutons.was_pressed('A')
    coupe = couper()
    avancer()
    regulation.attente = temps_ms + ATTENTE_S * 1000
    if arret:
        marche = False
    humidite = capteur.moisture()
    afficher()  # avant l'écriture, lente
    ecrire(depart, valeur, 1)
    ecrire(temps_ms, humidite, 0 if coupe else '')


def afficher(pompe=False):
    global page
    alarme = marche and regulation.alarme
    titre = 'Arrêt' if alarme else 'Arrosage'
    if pompe:
        etat = 'Pompe : marche'
    elif not coupe:
        titre, etat = 'Relais absent', 'Pompe à couper'
    elif humidite != humidite:
        etat = 'Capteur absent'
    elif not marche:
        etat = f'{regulation.bas} à {regulation.bas + regulation.ecart} %'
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
    if (titre, valeur, details) != page:
        page = (titre, valeur, details)
        dessiner(*page)


def dessiner(titre, valeur, details):
    ecran.clear()
    ecran.title(titre)
    ecran.value(valeur, unit=None if valeur == '--' else '%')
    ecran.subtitle(*details)
    ecran.show()


relais = Relay()
try:
    coupe = couper()  # avant tout : il a pu rester fermé
    from jacdac import MoistureSensor
    from releve import Recorder

    releve = Recorder('ARROSE', 'temps_s;humidite_sol_pct;pompe;doses', ecran)
    boutons = Buttons()  # après `Recorder`, qui a le sien
    boutons.begin()
    for bouton in ('A', 'UP', 'DOWN', 'LEFT', 'RIGHT'):
        boutons.was_pressed(bouton)  # oublie les appuis du démarrage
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
            regulation.deplacer(pas)

        if appui or pas or ticks_diff(ticks_ms(), mesure) >= MESURE_MS:
            mesure = ticks_ms()
            coupe = couper()  # un relais rebranché est vu ici
            humidite = capteur.moisture()
            if marche:
                if temps_ms >= echeance:
                    echeance = (temps_ms // (PERIODE_S * 1000) + 1) * PERIODE_S * 1000
                    releve.retry()  # après une écriture refusée
                    ecrire(temps_ms, humidite, 0 if coupe else '')
                    avancer()
                if coupe and regulation.juger(humidite, temps_ms):
                    arroser()
            afficher()
        sleep_ms(PAUSE_MS)
finally:
    try:
        for _ in range(5):  # ni un autre Ctrl-C ni une erreur n'empêchent d'ouvrir le relais
            try:
                coupe = False
                kbd_intr(-1)
                coupe = couper(True)
                break
            except BaseException:
                pass
        if not coupe:
            print('Relais non ouvert : couper la pompe')
        dessiner('Arrêt', '--', ['Relais ouvert' if coupe else 'Pompe à couper'])
    finally:
        kbd_intr(3)
