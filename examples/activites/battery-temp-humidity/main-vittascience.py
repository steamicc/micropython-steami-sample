"""Activité « Consommation du capteur de température et d'humidité », version en blocs.

Même mesure que `main.py` : le courant moyen de la batterie (5 mesures, une toutes les 0,5 s)
capteur au repos (OFF), puis en lisant la température (TEMP), l'humidité (HUM) et les deux
(BOTH), après 2 s de stabilisation, le capteur étant lu en boucle sans pause. Les moyennes
et les dernières valeurs lues partent sur la console série et s'affichent à l'écran, puis la
série recommence. Mesures valables sur batterie, USB débranché. Sans jauge de batterie, le
programme le dit sur la console et à l'écran, puis attend.

Il diffère de `main.py` : le temps se lit par `utime.ticks_ms()` et `utime.ticks_diff()`
(module `utime`) au lieu de `time` ; le texte des sept lignes de bilan est
écrit par le bloc « sous-titre » (une ligne par `\n`) au lieu de `show_lines()` ; le courant
change de signe en le soustrayant de la somme ; la console écrit des nombres arrondis
(`round`) au lieu de `{:.2f}` et `{:.1f}` ; et il n'y a pas de constante `N_MESURES`.

Matériel : jauge de batterie BQ27441, capteur de température et d'humidité (WSEN-HIDS sur V1a
et V1b, BME280 sur V1c) et écran de la carte.

Lancer depuis le dossier du programme : `mpremote mount . run main-vittascience.py`.
"""

from steami import Screen
from steami import Battery
from steami import Temperature
from steami import Humidity
import utime

steami_screen = Screen()
steami_screen.begin()
steami_battery = Battery()
steami_temperature = Temperature()
steami_humidity = Humidity()


def attendre(ms, lire_temp, lire_hum):
    """Attend ms millisecondes en lisant en boucle la température et/ou l'humidité."""
    global temp, hum
    debut = utime.ticks_ms()
    while utime.ticks_diff(utime.ticks_ms(), debut) < ms:
        if lire_temp:
            temp = steami_temperature.read()
        if lire_hum:
            hum = steami_humidity.read()


def mesurer_moyenne(lire_temp, lire_hum):
    """Moyenne de 5 lectures du courant, une toutes les 0,5 s (2 s de stabilisation avant)."""
    if lire_temp or lire_hum:
        attendre(2000, lire_temp, lire_hum)
    somme = 0
    for count in range(5):
        somme = somme - steami_battery.current()
        attendre(500, lire_temp, lire_hum)
    return somme / 5


if not steami_battery.begin():
    print('No battery gauge: ' + str(steami_battery.error()))
    steami_screen.clear()
    steami_screen.title('BATTERY')
    steami_screen.subtitle('No battery gauge' + '\n' + steami_battery.error())
    steami_screen.show()
    while True:
        utime.sleep(1)
temp = float('nan')
hum = float('nan')
while True:
    print('================================')
    repos = mesurer_moyenne(False, False)
    print('Consommation capteur OFF: ' + str(round(repos, 2)) + ' mA')
    utime.sleep(1)
    conso_temp = mesurer_moyenne(True, False)
    print(
        'Temp: '
        + str(round(temp, 1))
        + 'C, consommation TEMP: '
        + str(round(conso_temp, 2))
        + ' mA'
    )
    utime.sleep(1)
    conso_hum = mesurer_moyenne(False, True)
    print(
        'Hum: ' + str(round(hum, 1)) + '%, consommation HUM: ' + str(round(conso_hum, 2)) + ' mA'
    )
    utime.sleep(1)
    conso_both = mesurer_moyenne(True, True)
    print(
        'Temp: '
        + str(round(temp, 1))
        + 'C, Hum: '
        + str(round(hum, 1))
        + '%, consommation BOTH: '
        + str(round(conso_both, 2))
        + ' mA'
    )
    steami_screen.clear()
    steami_screen.subtitle(
        'Consommation'
        + '\n'
        + 'OFF : '
        + str(round(repos, 1))
        + ' mA'
        + '\n'
        + 'TEMP: '
        + str(round(conso_temp, 1))
        + ' mA'
        + '\n'
        + 'HUM : '
        + str(round(conso_hum, 1))
        + ' mA'
        + '\n'
        + 'BOTH: '
        + str(round(conso_both, 1))
        + ' mA'
        + '\n'
        + 'T:'
        + str(round(temp, 1))
        + 'C'
        + '\n'
        + 'H:'
        + str(round(hum, 1))
        + '%'
    )
    steami_screen.show()
    utime.sleep(5)
    steami_screen.clear()
    steami_screen.show()
    utime.sleep(1)
