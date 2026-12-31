"""Jauge de batterie : le journal de la batterie dans le fichier du disque USB.

Une ligne par minute dans un fichier CSV du disque USB de la carte, pour tracer la durée d'une
charge. Chaque ligne donne les secondes depuis le démarrage, la tension (mV), la charge (%), le
courant moyen (mA, négatif quand la batterie se décharge) et la capacité restante (mAh) :

    seconds,voltage_mv,charge_percent,current_ma,remaining_mah
    0,3987,82,-48,512
    60,3984,82,-47,511

ATTENTION : ce programme écrit dans la flash externe de la puce DAPLink (le fichier utilisateur
du disque USB de la carte). Avec `EFFACER_AU_DEMARRAGE` à `True`, il efface d'abord ce fichier.

Faire tourner la carte sur sa batterie, USB débranché, pendant la durée du test. Pour lire le
fichier, débrancher aussi la batterie : elle garde la puce DAPLink alimentée, et le disque
STeaMi liste le fichier tel qu'il était au démarrage de cette puce. Brancher ensuite le câble
USB et ouvrir BATTERY.CSV sur le disque (sans batterie, la jauge ne répond pas : le programme
s'arrête avant d'ajouter quoi que ce soit). Chaque ligne s'écrit aussi sur la console série
(`mpremote`) tant que l'USB est branché.

La puce DAPLink ne garde qu'un fichier : un nouveau lancement y ajoute des lignes, et les
secondes repartent de 0. Mettre `EFFACER_AU_DEMARRAGE` à `True` pour repartir d'un fichier vide
(effacer une flash pleine prend environ 20 s).

Matériel : la jauge BQ27441 et la puce DAPLink, sur le bus I2C interne de la carte
(`Steami.i2c()`), sur toutes les révisions. Une batterie branchée est nécessaire. Aucun montage.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from bq27441 import BQ27441
from daplink_bridge import DaplinkBridge
from daplink_bridge.const import DAPLINK_BRIDGE_WHO_AM_I_VAL
from daplink_flash import DaplinkFlash
from steami import Steami

# Une ligne par minute : environ 25 octets, donc une journée prend environ 36 Ko des 8 Mo
# de la flash.
PERIODE_MS = 60000

# Mettre à True pour effacer la flash du DAPLink au démarrage (DESTRUCTIF).
EFFACER_AU_DEMARRAGE = False

ENTETE = 'seconds,voltage_mv,charge_percent,current_ma,remaining_mah'


def arreter(message):
    """Écrit un message et s'arrête : le journal ne peut pas marcher sans la jauge
    ou la flash."""
    print(message)
    raise SystemExit


i2c = Steami.i2c()

try:
    jauge = BQ27441(i2c)
except OSError:
    jauge = None

if jauge is None:
    arreter('BQ27441 absent : vérifier le câblage.')

pont = DaplinkBridge(i2c)
flash = DaplinkFlash(pont)

try:
    pont_trouve = pont.device_id() == DAPLINK_BRIDGE_WHO_AM_I_VAL
except OSError:
    pont_trouve = False

if not pont_trouve:
    arreter('Pont DAPLink introuvable.')

if EFFACER_AU_DEMARRAGE:
    # clear_flash() n'attend pas la fin de l'effacement : read_sector() l'attend, et un
    # fichier effacé se lit 0xFF.
    try:
        flash.clear_flash()
        efface = flash.read_sector(0)[0] == 0xFF
    except OSError:
        efface = False
    if not efface:
        arreter('Effacement du fichier impossible.')

try:
    flash.set_filename('BATTERY', 'CSV')
except OSError:
    arreter('Nommage du fichier impossible.')

# Le fichier finit à son premier octet 0xFF : quand le tout premier octet est 0xFF, le fichier
# est vide et il lui faut l'en-tête CSV. (read(1) rendrait cet octet brut au lieu de s'y
# arrêter.) Si la lecture échoue, l'en-tête s'écrit quand même, comme dans le croquis Arduino.
try:
    fichier_vide = flash.read_sector(0)[0] == 0xFF
except OSError:
    fichier_vide = True

if fichier_vide:
    try:
        flash.write_line(ENTETE)
    except OSError:
        print('Écriture impossible (flash pleine ?).')

print('Journal dans BATTERY.CSV, une ligne par minute.')

debut_ms = ticks_ms()

while True:
    try:
        ligne = '{},{},{},{},{}'.format(
            ticks_diff(ticks_ms(), debut_ms) // 1000,
            jauge.voltage_mv(),
            jauge.state_of_charge(),
            jauge.current_average(),
            jauge.capacity_remaining(),
        )
    except OSError:
        # La jauge ne répond plus quand la batterie est retirée : sauter cette ligne et
        # réessayer à la période suivante.
        print('Lecture du BQ27441 impossible.')
        sleep_ms(PERIODE_MS)
        continue

    try:
        flash.write_line(ligne)
    except OSError:
        print('Écriture impossible (flash pleine ?).')
    else:
        print('Enregistré : ' + ligne)

    sleep_ms(PERIODE_MS)
