"""Fiche I-Novmicro : collecter des données avec la STeaMi, version en blocs Vittascience.

D'après la fiche Collecter des données avec la STeaMi du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Même programme que `main.py`, écrit comme les blocs le régénèrent : une ligne dans le fichier
MESURES.CSV du disque USB toutes les 10 secondes, A pour démarrer, mettre en pause et reprendre, B
tenu pendant le démarrage pour effacer le fichier. Sur la révision V1c, la carte chauffe : elle
indique environ 4,7 °C de plus que l'air ambiant, et donc une humidité plus basse.

Pour voir le fichier sur le lecteur STEAMI, débrancher le câble USB, et aussi la batterie si elle
est branchée, puis rebrancher (le bouton Reset ne suffit pas).

Matériel : le capteur d'environnement, l'écran, les boutons A et B et la mémoire du disque USB de la
carte, sur toutes les révisions. Aucun montage.

Firmware STeaMi MicroPython v0.71.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Buttons
from steami import Humidity
from steami import Pressure
from steami import Screen
from steami import Temperature
from steami import UsbFile
import utime

steami_screen = Screen()
steami_screen.begin()
steami_usbfile = UsbFile()
steami_buttons = Buttons()
steami_temperature = Temperature()
steami_pressure = Pressure()
steami_humidity = Humidity()

INTERVALLE_MS = 10000


def afficher_message(texte, detail):
    steami_screen.clear()
    steami_screen.title('Mesures')
    steami_screen.value(texte)
    steami_screen.subtitle(detail)
    steami_screen.show()


def afficher_mesure(titre, temperature, pression, humidite):
    steami_screen.clear()
    steami_screen.title(str(titre))
    steami_screen.value(temperature, unit='°C')
    steami_screen.subtitle(str(pression) + ' hPa', str(humidite) + ' %')
    steami_screen.show()


disque_pret = steami_usbfile.set_name('MESURES', 'CSV')
if disque_pret:
    if steami_buttons.is_pressed('B'):
        afficher_message('...', 'Effacement')
        steami_usbfile.clear()
    if steami_usbfile.is_empty():
        steami_usbfile.write_line(str('temps_s;temperature_C;pression_hPa;humidite_pct'))
    print('Prêt. Appuyer sur A pour démarrer.')
    afficher_message('A', 'pour démarrer')
else:
    print('Disque USB indisponible.')
    afficher_message('--', 'Pas de disque')
enregistrement = False
mesure_immediate = False
numero = 0
debut = utime.ticks_ms()
derniere_mesure = debut
while disque_pret:
    if steami_buttons.was_pressed('A'):
        enregistrement = not enregistrement
        if enregistrement:
            mesure_immediate = True
            if numero == 0:
                debut = utime.ticks_ms()
        else:
            print('Pause.')
            afficher_message('A', 'pour reprendre')
    if enregistrement:
        if (
            mesure_immediate
            or utime.ticks_diff(utime.ticks_ms(), derniere_mesure) >= INTERVALLE_MS
        ):
            mesure_immediate = False
            derniere_mesure = utime.ticks_ms()
            numero = numero + 1
            temps_s = int(utime.ticks_diff(derniere_mesure, debut) / 1000)
            temperature = round(steami_temperature.read(), 1)
            pression = round(steami_pressure.read(), 1)
            humidite = round(steami_humidity.read(), 1)
            ligne = (
                str(temps_s) + ';' + str(temperature) + ';' + str(pression) + ';' + str(humidite)
            )
            steami_usbfile.write_line(str(ligne))
            print(str(ligne))
            afficher_mesure('Mesure ' + str(numero), temperature, pression, humidite)
    utime.sleep_ms(20)
