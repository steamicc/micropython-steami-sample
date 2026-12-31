"""Microphone : le journal sonore dans le fichier du disque USB.

ATTENTION : ce programme écrit dans la flash externe de la puce DAPLink (le fichier utilisateur
du disque USB de la carte), et efface ce fichier quand le bouton A est tenu enfoncé au démarrage.

Le microphone (IMP34DT05) mesure le son par fenêtres de 1 s. Toutes les `PERIODE_JOURNAL_S`
secondes, le programme ajoute une ligne au fichier utilisateur que la puce DAPLink garde dans sa
flash externe :

    seconds,leq_db_spl,max_db_spl,peak

  - seconds : le temps depuis le lancement du programme,
  - leq_db_spl : le niveau moyen de la période, comme le calcule un sonomètre (la moyenne de
    l'énergie du son, pas celle des valeurs en dB),
  - max_db_spl : le niveau de la fenêtre de 1 s la plus forte de la période,
  - peak : le plus fort échantillon de la période, en unités PCM (32767 = saturation).

Les valeurs en dB SPL sont des estimations tirées de la sensibilité de la fiche technique, sans
étalonnage : les comparer à un sonomètre et corriger avec `set_level_offset()`.

La puce DAPLink ne garde qu'un fichier utilisateur, partagé avec les autres programmes qui
enregistrent des mesures : le programme le nomme SOUND.CSV s'il n'a pas encore de nom, et ne
l'efface jamais de lui-même. Tenir le bouton A pendant le démarrage pour l'effacer. La LED bleue
s'allume pendant l'écriture d'une ligne. Débrancher et rebrancher la carte pour voir les lignes
dans le fichier du disque USB STeaMi, puis l'ouvrir dans un tableur pour tracer la courbe. Chaque
ligne s'écrit aussi sur la console série (`mpremote`).

Matériel : le microphone PDM IMP34DT05, la puce DAPLink (bus I2C interne, `Steami.i2c()`), le
bouton A et la LED bleue de la carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

import math
from time import sleep_ms, ticks_diff, ticks_ms

from daplink_bridge import DaplinkBridge
from daplink_bridge.const import DAPLINK_BRIDGE_WHO_AM_I_VAL
from daplink_flash import DaplinkFlash
from im34dt05 import IMP34DT05, rms_to_dbfs
from steami import Buttons, Led, Steami

FENETRE_MS = 1000  # un niveau par seconde
PERIODE_JOURNAL_S = 10  # une ligne CSV toutes les 10 fenêtres

ENTETE = 'seconds,leq_db_spl,max_db_spl,peak'


def arreter(message):
    """Écrit un message et s'arrête : le journal ne peut pas marcher sans la flash
    ou le microphone."""
    print(message)
    raise SystemExit


def en_db_spl(rms, ref_dbfs, ref_db_spl):
    # L'estimation en dB SPL est la valeur en dBFS décalée d'une constante qui dépend du volume
    # et de set_level_offset() : la prendre d'une fenêtre mesurée.
    return rms_to_dbfs(rms) + (ref_db_spl - ref_dbfs)


debut_ms = ticks_ms()

led = Led()
led.off()
boutons = Buttons()
boutons.begin()

pont = DaplinkBridge(Steami.i2c())  # le bus interne de la carte
flash = DaplinkFlash(pont)

try:
    pont_trouve = pont.device_id() == DAPLINK_BRIDGE_WHO_AM_I_VAL
except OSError:
    pont_trouve = False
if not pont_trouve:
    arreter('Pont DAPLink introuvable.')

# Un fichier jamais nommé a une zone de nom effacée : ses octets 0xFF ne sont pas du texte,
# donc get_filename() lève UnicodeError (une ValueError).
try:
    nom, extension = flash.get_filename()
except ValueError:
    try:
        flash.set_filename('SOUND', 'CSV')
        nom, extension = flash.get_filename()
    except (OSError, ValueError):
        arreter('Nommage du fichier impossible.')
print('Fichier : {}.{}'.format(nom, extension))

if boutons.is_pressed('A'):
    print('Bouton A tenu : effacement du fichier...')
    # clear_flash() n'attend pas la fin de l'effacement : read_sector() l'attend, et un
    # fichier effacé se lit 0xFF.
    try:
        flash.clear_flash()
        flash.read_sector(0)
    except OSError:
        arreter('Effacement du fichier impossible.')

# Un fichier neuf ou effacé commence par l'en-tête CSV. Le fichier finit à son premier octet
# 0xFF : quand le tout premier octet est 0xFF, le fichier est vide.
try:
    fichier_vide = flash.read_sector(0)[0] == 0xFF
except OSError:
    fichier_vide = True
if fichier_vide:
    try:
        flash.write_line(ENTETE)
    except OSError:
        print('Écriture impossible (flash pleine ?).')

micro = IMP34DT05()
if not micro.begin():
    arreter("Microphone absent : vérifier qu'il s'agit d'une carte STeaMi.")
micro.set_level_window_ms(FENETRE_MS)

print('Journal du niveau sonore toutes les {} s.'.format(PERIODE_JOURNAL_S))

# Cumulés sur la période en cours.
somme_carres = 0.0  # somme des carrés du RMS des fenêtres
rms_max = 0.0
pic_max = 0
fenetres = 0

try:
    while True:
        if not micro.level_ready():
            sleep_ms(10)  # la fenêtre de 1 s en cours n'est pas finie
            continue

        rms, pic, dbfs, db_spl = micro.level()
        if math.isnan(rms):
            continue
        somme_carres += rms * rms
        rms_max = max(rms_max, rms)
        pic_max = max(pic_max, pic)
        fenetres += 1
        if fenetres < PERIODE_JOURNAL_S:
            continue

        leq = en_db_spl(math.sqrt(somme_carres / fenetres), dbfs, db_spl)
        plus_fort = en_db_spl(rms_max, dbfs, db_spl)
        ligne = '{},{:.1f},{:.1f},{}'.format(
            ticks_diff(ticks_ms(), debut_ms) // 1000, leq, plus_fort, pic_max
        )
        somme_carres = 0.0
        rms_max = 0.0
        pic_max = 0
        fenetres = 0

        # Environ 6 ms par octet ; le microphone continue de mesurer pendant ce temps.
        led.on(Led.BLUE)
        try:
            flash.write_line(ligne)
        except OSError:
            print('Écriture impossible (flash pleine ?).')
        else:
            print(ligne)
        finally:
            led.off(Led.BLUE)
except KeyboardInterrupt:
    pass
finally:
    led.off()
    micro.end()
