"""Activité « Calibrer les capteurs », outil de l'enseignant : corriger le capteur de référence.

**Ce programme modifie la carte** : il écrit la correction du capteur de température de
référence (BME280 sur une V1c, WSEN-HIDS sur une V1a ou une V1b) dans la zone de configuration
du DAPLink, sous la clé `tc`. Les autres réglages de la zone (nom de la carte, révision, autres
calibrations) sont gardés. La couche `steami` applique ensuite cette correction d'elle-même :
la classe `Temperature` et les blocs de température donnent la valeur corrigée.

Le programme affiche en continu la mesure du capteur seul (moyenne des 10 dernières
secondes). Quand elle ne bouge plus, MENU la retient ; A et B règlent alors la valeur d'un
thermomètre posé à côté de la carte (pas de 0,1 °C), MENU la valide. Il affiche la
correction, valeur corrigée = mesure + décalage avec décalage = référence - mesure (gain 1).
A l'enregistre, B annule sans rien écrire. Il relit ensuite la zone et affiche la correction
relue.

À lancer **après** l'outil `calibrate_temperature.py` de micropython-steami-lib, si celui-ci
sert aussi : il aligne les autres capteurs de la carte sur le capteur de référence, et remet la
correction de ce dernier à gain 1 et décalage 0, ce qui effacerait celle de ce programme.

Attendre une dizaine de minutes avant d'appuyer sur MENU, carte et thermomètre loin d'une main, d'une
lampe ou d'un ordinateur. La carte chauffe : la correction contient cet échauffement et ne vaut
que pour la même utilisation de la carte (écran allumé, radio, alimentation).

L'ouverture et l'enregistrement de la zone reprennent les fonctions `open_config()` et
`save_config()` de `lib/steami_config/examples/calibrate_temperature.py` de
micropython-steami-lib (relecture d'une zone vide, zone qui n'est pas du JSON, nouvel essai
après un échec d'écriture), avec leurs messages en anglais. Sans zone de configuration, avec
une zone illisible, sur une révision inconnue, quand le capteur ne répond pas ou quand le
décalage dépasse 15 °C (plus sûrement une erreur de saisie ou de thermomètre), rien n'est
écrit.

Matériel : le capteur de température et l'écran de la carte, un thermomètre.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from calibration import ask_value, mean, number
from daplink_bridge import DaplinkBridge
from daplink_bridge.const import DAPLINK_BRIDGE_WHO_AM_I_VAL
from show_lines import show_lines
from steami import Buttons, Release, Screen, Steami
from steami_config import SteamiConfig, SteamiConfigSaveError

NB_MESURES = 10  # moyenne glissante, une mesure par seconde
PERIODE_MS = 1000
PAS_C = 0.1
DECALAGE_MAX_C = 15.0  # au-delà, une erreur de saisie ou de thermomètre est plus probable

ecran = Screen()
ecran.begin()
boutons = Buttons()
boutons.begin()


def afficher(lignes):
    ecran.clear()
    show_lines(ecran, lignes)
    ecran.show()


def arreter(console, ecran_lignes):
    print(console)
    afficher(ecran_lignes)
    raise SystemExit


# Les deux fonctions suivantes sont celles de calibrate_temperature.py (micropython-steami-lib),
# recopiées telles quelles : mêmes précautions, mêmes messages.


def bridge_detected(bridge):
    """True when the DAPLink bridge answers with its WHO_AM_I value."""
    try:
        return bridge.device_id() == DAPLINK_BRIDGE_WHO_AM_I_VAL
    except OSError:
        return False


def open_config(bridge, config, found_at_startup):
    """Load the config zone; True when it can be used, False after printing why not."""
    if not bridge_detected(bridge):
        print('DAPLink bridge not detected.')
        return False
    if not bridge.has_config_zone():
        print('No config zone: update the DAPLink firmware of the board.')
        return False
    for attempt in range(3):
        if attempt:
            sleep_ms(200)
        try:
            config.load_strict()
        except ValueError:
            print('The config zone does not hold valid JSON: nothing changed.')
            return False
        if not config.is_empty():
            return True
    if found_at_startup:
        print(
            'The config zone reads empty, but the board read it at startup: '
            'nothing changed, reset the board and try again.'
        )
        return False
    print('The config zone is empty: a new one is written.')
    return True


def save_config(config):
    """Save config; True once saved, False after printing why it failed."""
    for attempt in range(3):
        if attempt:
            sleep_ms(200)
            print('Saving again...')
        try:
            config.save()
            return True
        except SteamiConfigSaveError as err:
            print('\nSave failed: {}.'.format(err))
            if not err.zone_may_be_empty:
                print('The config zone was not changed: nothing saved.')
                return False
    print(
        'The config zone may now be empty: the settings it held (board name, '
        'revision, calibrations) are lost and must be saved again. Run this '
        'example again; if it reports that the zone does not hold valid '
        'JSON, erase the zone first with the erase_config example.'
    )
    return False


release = Steami.begin()
if release == Release.UNKNOWN:
    arreter(
        'Révision de carte inconnue : appeler Steami.begin("V1c") (ou "V1b", "V1a").',
        ['Révision', 'inconnue'],
    )

if release == Release.V1C:
    nom, capteur = 'bme280', Steami.bme280()
else:
    nom, capteur = 'wsen_hids', Steami.wsen_hids()
if capteur is None:
    arreter('Le capteur de référence {} ne répond pas.'.format(nom), ['Pas de capteur'])

bridge = DaplinkBridge(Steami.i2c())
config = SteamiConfig(bridge)
board_config = Steami.config()  # ce que la carte a lu dans la zone au démarrage
if not open_config(bridge, config, board_config is not None and not board_config.is_empty()):
    arreter("Rien n'a été écrit.", ['Zone de config', 'inutilisable'])

capteur.set_temp_offset(0.0)  # mesurer le capteur seul


def lire():
    try:
        return capteur.temperature()
    except OSError:
        return float('nan')


# Comme le programme des élèves : moyenne des 10 dernières secondes, affichée en continu,
# jusqu'à MENU. Attendre qu'elle ne bouge plus avant d'appuyer.
print('Attendre que la mesure soit stable (une dizaine de minutes), puis MENU.')
mesures = []
dernier = ticks_ms() - PERIODE_MS
while True:
    if ticks_diff(ticks_ms(), dernier) >= PERIODE_MS:
        dernier = ticks_ms()
        mesures.append(lire())
        mesures = mesures[-NB_MESURES:]
        mesure = mean(mesures)
        if mesure != mesure:  # nan
            afficher(['Mesure', 'impossible'])
        else:
            afficher(['Carte (C)', number(mesure, 1), 'MENU : référence'])
    if boutons.was_pressed('MENU'):
        mesure = mean(mesures)
        if len(mesures) == NB_MESURES and mesure == mesure:
            break
        print('Pas encore {} mesures valides : attendre, puis MENU.'.format(NB_MESURES))
        if len(mesures) < NB_MESURES:
            afficher(['Patienter', 'encore {} s'.format(NB_MESURES - len(mesures))])
            sleep_ms(PERIODE_MS)
    sleep_ms(50)
print('Capteur {} : {:.2f} °C (moyenne sur {} s)'.format(nom, mesure, NB_MESURES))

reference = ask_value(ecran, boutons, 'Thermomètre', round(mesure, 1), PAS_C, 'C', 1)
decalage = reference - mesure
if abs(decalage) > DECALAGE_MAX_C:
    arreter(
        "Décalage de {:+.2f} °C, au-delà de {:.0f} °C : rien n'a été écrit. "
        'Vérifier le thermomètre et la valeur saisie.'.format(decalage, DECALAGE_MAX_C),
        ['Décalage', 'trop grand', 'rien écrit'],
    )
print(
    'Référence {:.1f} °C : décalage à enregistrer = {:+.2f} °C (gain 1).'.format(
        reference, decalage
    )
)
afficher(['Décalage', number(decalage, 2, True) + ' C', 'A : enregistrer', 'B : annuler'])

while True:
    touche = boutons.wait_for_press()
    if touche == 'B':
        arreter("Annulé : rien n'a été écrit.", ['Annulé'])
    if touche == 'A':
        break

config.set_temperature_calibration(nom, gain=1.0, offset=decalage)
if nom == 'wsen_hids':
    # steami lit l'ancienne clé "hts" quand "hid" est neutre : la retirer, comme l'outil.
    config.clear_temperature_calibration('hts221')
if not save_config(config):
    arreter("Échec de l'enregistrement.", ['Échec'])

try:
    config.load_strict()
except (OSError, ValueError):
    arreter('La zone de configuration ne se relit pas.', ['Relecture', 'impossible'])
relue = config.get_temperature_calibration(nom)
if relue is None:
    arreter('La correction relue est absente.', ['Relecture', 'impossible'])
print(
    'Enregistré et relu : {} gain={:.4f} décalage={:+.2f} °C.'.format(
        nom, relue['gain'], relue['offset']
    )
)
afficher(['Enregistré', number(relue['offset'], 2, True) + ' C'])
