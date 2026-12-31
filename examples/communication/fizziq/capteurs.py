"""Les capteurs à envoyer à FizziQ : ceux de la carte, et les modules Jacdac trouvés tout seuls.

FizziQ choisit les noms : il ne connaît que des grandeurs, et un canal de 0 à 5. Chaque module prend
le premier canal libre de sa grandeur et le garde, même débranché. Au démarrage, les modules sont
rangés par identifiant : les mêmes modules ont donc toujours les mêmes noms.

Bibliothèque : `jacdac`, à installer pour lire des modules Jacdac :
`mpremote mip install github:steamicc/micropython-steami-lib/lib/jacdac`.
"""

from time import sleep_ms

import jacdac
from fizziq import (
    ACCELERATION,
    ANALOGIQUE,
    CANAUX,
    DISTANCE,
    HUMIDITE,
    ECLAIREMENT,
    PRESSION,
    TEMPERATURE,
)
from steami import Accelerometer, Distance, Humidity, Pressure, Steami, Temperature

G = 9.81  # m/s² pour 1 g
SONAR_MAX = 4000  # mm ; au-delà, le sonar n'a pas reçu d'écho
ATTENTE = 1500  # ms ; chaque module s'annonce deux fois par seconde

# Pour chaque service Jacdac : le pilote et sa méthode, le nom à l'écran, la grandeur de FizziQ,
# le facteur vers l'unité envoyée, et cette unité. La lumière est un pourcentage, que FizziQ
# affiche en lux ; ce qu'il ne connaît pas part en « Analogique ».
SERVICES = {
    0x141A6B8A: ('SonarSensor', 'distance', 'sonar', DISTANCE, 10, 'mm'),
    0x17DC9A1C: ('SolarSensor', 'light_level', 'lumière', ECLAIREMENT, 1, '%'),
    0x1D4AA3B3: ('MoistureSensor', 'moisture', 'sol', HUMIDITE, 1, '%'),
    0x1421BAC7: ('EnvSensor', 'temperature', 'air', TEMPERATURE, 1, '°C'),
    0x16C810B8: ('EnvSensor', 'humidity', 'air', HUMIDITE, 1, '%'),
    0x1F140409: ('Accelerometer', 'strength', 'accéléro', ACCELERATION, G, 'm/s2'),
    0x12FE180F: ('MagnetSensor', 'strength', 'aimant', ANALOGIQUE, 1, '%'),
    0x10FA29C9: ('RotaryButton', 'position', 'molette', ANALOGIQUE, 1, 'crans'),
    0x1F274746: ('Slider', 'position', 'curseur', ANALOGIQUE, 1, '%'),
    0x1E9778C5: ('PhSensor', 'ph', 'pH', ANALOGIQUE, 1, ''),
}


def id_court(identifiant):
    """Quatre caractères, comme XA37 : ceux que montrent aussi les outils Jacdac."""
    h = 0x811C9DC5
    for octet in identifiant:
        h = (h * 0x1000193 & 0xFFFFFFFF) ^ octet
    h = (h ^ h >> 30) & 0x3FFFFFFF
    return '{}{}{}{}'.format(
        chr(65 + h % 26), chr(65 + h // 26 % 26), h // 676 % 10, h // 6760 % 10
    )


class Capteur:
    """Un instrument de FizziQ : ce qu'il montre, et comment le lire."""

    module = None  # l'objet de la bibliothèque jacdac ; None pour la carte
    appareil = None  # l'identifiant du module Jacdac
    canal = 0
    valeur = None  # la dernière mesure, None si elle manque

    def __init__(self, nom, grandeur, unite, lire):
        self.nom = nom
        self.grandeur = grandeur
        self.unite = unite
        self._lire = lire

    def mesurer(self):
        valeur = self._lire()
        # nan (différent de lui-même) : pas de mesure ; la distance de la carte donne alors -1.
        absente = valeur != valeur or (self.grandeur is DISTANCE and valeur < 0)
        self.valeur = None if absente else valeur
        return self.valeur


def lecteur_carte(capteur):
    if isinstance(capteur, Accelerometer):
        return lambda: capteur.strength() * G
    return capteur.read


def lecteur(module, methode, facteur):
    lire = getattr(module, methode)
    if methode != 'distance':
        return lambda: lire() * facteur
    lectures = []

    def lire_sonar():
        # Le sonar saute d'une lecture à l'autre : garder celle du milieu des trois dernières.
        mm = lire() * facteur
        if not mm <= SONAR_MAX:  # vrai aussi pour nan
            return jacdac.NAN
        lectures.append(mm)
        if len(lectures) > 3:
            lectures.pop(0)
        return sorted(lectures)[len(lectures) // 2]

    return lire_sonar


class Capteurs:
    def __init__(self):
        # Les messages de la bibliothèque contiennent « : », FizziQ Web les prendrait pour des
        # mesures. Ceux de Jacdac sont inutiles, l'écran montre les modules présents.
        jacdac._say = lambda *_: None
        Steami.set_logger(lambda message: print(message.replace(':', ' ')))
        self.pilotes_absents = False
        self._carte = []
        for classe, grandeur, unite in (
            (Distance, DISTANCE, 'mm'),
            (Accelerometer, ACCELERATION, 'm/s2'),
            (Temperature, TEMPERATURE, '°C'),
            (Humidity, HUMIDITE, '%'),
            (Pressure, PRESSION, 'hPa'),
        ):
            capteur = classe()
            if capteur.begin():
                self._carte.append(Capteur('carte', grandeur, unite, lecteur_carte(capteur)))
            else:
                self.pilotes_absents = True
        self._modules = []
        self._connus = set()
        self.liste = []
        # Attendre toutes les annonces : les canaux suivent ainsi les identifiants, et non l'ordre
        # d'arrivée, qui change à chaque démarrage.
        for _ in range(ATTENTE // 20):
            jacdac.get_bus().poll()
            sleep_ms(20)
        self.chercher()

    def chercher(self):
        """Ajoute les modules branchés depuis le dernier appel, et refait la liste."""
        bus = jacdac.get_bus()
        bus.poll()
        for appareil in bus.devices():  # par ordre d'identifiant
            if appareil.id not in self._connus and appareil.services:
                self._connus.add(appareil.id)
                self._ajouter(bus, appareil)
        # Un module remplace le capteur de la carte qui mesure la même grandeur.
        prises = [c.grandeur for c in self._modules]
        self.liste = self._modules + [c for c in self._carte if c.grandeur not in prises]

    def _ajouter(self, bus, appareil):
        modules = {}  # l'Env Sensor donne deux mesures avec un seul objet
        for service in SERVICES:
            if service not in appareil.services:
                continue
            pilote, methode, nom, grandeur, facteur, unite = SERVICES[service]
            occupes = [c.canal for c in self._modules if c.grandeur is grandeur]
            libres = [canal for canal in range(CANAUX) if canal not in occupes]
            if not libres:
                continue  # FizziQ n'a que six canaux par grandeur
            if pilote not in modules:
                try:
                    classe = getattr(jacdac, pilote)
                except AttributeError:
                    self.pilotes_absents = True
                    continue
                modules[pilote] = self._lier(bus, classe, appareil)
            module = modules[pilote]
            capteur = Capteur(
                f'{nom} {id_court(appareil.id)}',
                grandeur,
                unite,
                lecteur(module, methode, facteur),
            )
            capteur.module = module
            capteur.appareil = appareil.id
            capteur.canal = libres[0]
            self._modules.append(capteur)

    def _lier(self, bus, classe, appareil):
        """Un objet de la bibliothèque pour ce module-là, comme le fait `choose()`."""
        numero = -1000 - len(self._connus)  # négatif : jamais un numéro choisi par un programme
        module = classe(numero)
        module._bound_once = True
        bus._holders[classe, numero] = appareil.id
        return module

    def est_branche(self, capteur):
        if capteur.module is None:
            return True
        return any(a.id == capteur.appareil for a in jacdac.get_bus().devices())

    def mesurer(self, capteur):
        """La mesure, ou None. Un module débranché n'est pas interrogé."""
        if not self.est_branche(capteur):
            capteur.valeur = None
            return None
        return capteur.mesurer()
