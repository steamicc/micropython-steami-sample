"""Stockage : lire la configuration, version en blocs Vittascience.

Affiche le nom de la carte, puis, pour la boussole, l'accéléromètre et le micro, si un étalonnage
est enregistré (`True` ou `False`), puis se termine. Ne modifie rien.

C'est le programme en blocs de la page Stockage du wiki, écrit comme les blocs de la zone de
configuration le régénèrent ; `main.py` est la version complète. Il diffère de `main.py` :
  - le nom est vide quand la zone n'en contient pas, ou quand le DAPLink n'a pas de zone de
    configuration (pas de message dédié) ;
  - il n'affiche ni le code de révision ni la release, mais les étalonnages enregistrés.

Matériel : zone de configuration du DAPLink, aucun montage. Même programme sur toutes les
révisions.

Firmware STeaMi MicroPython v0.64.2 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Steami


def steami_board_name():
    config = Steami.config()
    if not config:
        return ''
    return config.board_name or ''


def steami_calibration_stored(sensor):
    config = Steami.config()
    if not config:
        return False
    if sensor == 'magnetometer':
        return bool(config.get_magnetometer_calibration())
    if sensor == 'accelerometer':
        return bool(config.get_accelerometer_calibration())
    if sensor == 'microphone':
        return bool(config.get_microphone_calibration())
    return bool(config.get_temperature_calibration(sensor))


print('Nom : ' + steami_board_name())
print('Boussole : ' + str(steami_calibration_stored('magnetometer')))
print('Accéléromètre : ' + str(steami_calibration_stored('accelerometer')))
print('Micro : ' + str(steami_calibration_stored('microphone')))
