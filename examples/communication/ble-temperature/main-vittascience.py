"""Communication : thermomètre Bluetooth, version en blocs Vittascience.

Annonce le service standard Environmental Sensing (0x181A), dont la caractéristique Temperature
(0x2A6E) contient la température en centièmes de degré, mise à jour chaque seconde. Sans fin
(Ctrl-C pour arrêter). Une application de test Bluetooth (nRF Connect, LightBlue) s'y connecte et
lit la valeur. Un seul appareil connecté à la fois : l'annonce reprend après la déconnexion.

C'est le programme en blocs de la page Bluetooth du wiki, écrit comme le bloc « thermomètre
Bluetooth » le régénère ; `main.py` est la version complète (aioble et asyncio). Il diffère de
`main.py` :
  - la carte s'annonce sous le nom `STeaMi-` suivi des 4 derniers chiffres de son adresse, au lieu
    de `STeaMi-temp` ;
  - la valeur se lit mais ne s'envoie pas d'elle-même (pas d'abonnement) ;
  - rien ne s'affiche sur la console série.

Matériel : aucun montage ; la pile radio BLE HCI Layer doit être installée sur la carte. Le bloc
utilise la radio seul : ni les blocs Radio ni la liaison avec un téléphone dans le même programme.
Même programme sur toutes les révisions.

Firmware STeaMi MicroPython v0.64.2 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-] quitte mpremote.
"""

from steami import Temperature
import bluetooth
import utime

steami_temperature = Temperature()


def steami_ble_thermometer():
    ble = bluetooth.BLE()
    ble.active(True)
    handle = ble.gatts_register_services(
        ((bluetooth.UUID(6170), ((bluetooth.UUID(10862), bluetooth.FLAG_READ),)),)
    )[0][0]
    name = 'STeaMi-{:02X}{:02X}'.format(*ble.config('mac')[1][-2:]).encode()
    advert = bytes([2, 1, 6, 3, 3, 26, 24, len(name) + 1, 9]) + name

    def irq(event, data):
        if event == 2:
            ble.gap_advertise(250000, adv_data=advert, connectable=True)

    def publish(celsius):
        if celsius == celsius:
            hundredths = int(celsius * 100)
            ble.gatts_write(handle, bytes([hundredths & 255, hundredths >> 8 & 255]))

    ble.irq(irq)
    ble.gap_advertise(250000, adv_data=advert, connectable=True)
    return publish


steami_ble_publish = steami_ble_thermometer()

while True:
    steami_ble_publish(steami_temperature.read())
    utime.sleep_ms(1000)
