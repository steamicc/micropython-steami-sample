"""Activité « Consommation du capteur de température et d'humidité ».

Mesure le courant moyen de la batterie (5 mesures, une toutes les 0,5 s) capteur au
repos (OFF), puis en lisant la température (TEMP), l'humidité (HUM) et les deux
(BOTH), après 2 s de stabilisation. Affiche les moyennes et les dernières valeurs,
puis recommence. Un tour dure environ 25 s.

Matériel : jauge de batterie BQ27441, capteur de température et d'humidité (WSEN-HIDS
sur V1a et V1b, BME280 sur V1c, choisi par la couche `steami`) et écran de la carte.

Pendant les séries TEMP, HUM et BOTH, le capteur est lu en boucle, sans pause, de la
stabilisation à la dernière mesure. Température et humidité viennent de la même puce.

Mesures valables sur batterie, USB débranché : avec l'USB, la jauge voit la charge
(courant positif). Le courant est négatif en décharge, le programme change son signe
pour afficher une consommation positive.

Sans jauge de batterie (BQ27441 absente, erreur E10), le programme le dit sur la console et
à l'écran au lieu de mesurer 0 mA, puis attend sans rien faire (RESET le relance).

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

from time import sleep, ticks_diff, ticks_ms

from show_lines import show_lines
from steami import Battery, Humidity, Screen, Temperature

N_MESURES = 5

ecran = Screen()
ecran.begin()  # en premier : l'image prend beaucoup de mémoire
batterie = Battery()
if not batterie.begin():
    print('No battery gauge:', batterie.error())
    ecran.clear()
    ecran.title('BATTERY')
    ecran.subtitle('No battery gauge', batterie.error())
    ecran.show()
    while True:
        sleep(1)
temperature = Temperature()
humidite = Humidity()

temp = float('nan')  # dernières valeurs lues
hum = float('nan')


def attendre(ms, lire_temp, lire_hum):
    """Attend ms millisecondes en lisant en boucle la température et/ou l'humidité."""
    global temp, hum
    debut = ticks_ms()
    while True:
        if lire_temp:
            temp = temperature.read()
        if lire_hum:
            hum = humidite.read()
        if ticks_diff(ticks_ms(), debut) >= ms:
            break


def mesurer_moyenne(lire_temp, lire_hum):
    """Moyenne de N_MESURES lectures du courant, une toutes les 0,5 s.

    Quand le capteur est lu, la série commence par 2 s de stabilisation.
    """
    if lire_temp or lire_hum:
        attendre(2000, lire_temp, lire_hum)  # stabilisation
    somme = 0
    for _ in range(N_MESURES):
        somme += -batterie.current()  # négatif en décharge : consommation positive
        attendre(500, lire_temp, lire_hum)
    return somme / N_MESURES


while True:
    print('================================')

    # 1. Capteur au repos
    repos = mesurer_moyenne(False, False)
    print(f'Consommation capteur OFF: {repos:.2f} mA')
    sleep(1)

    # 2. Température seule
    conso_temp = mesurer_moyenne(True, False)
    print(f'Temp: {temp:.1f}C, consommation TEMP: {conso_temp:.2f} mA')
    sleep(1)

    # 3. Humidité seule
    conso_hum = mesurer_moyenne(False, True)
    print(f'Hum: {hum:.1f}%, consommation HUM: {conso_hum:.2f} mA')
    sleep(1)

    # 4. Température et humidité
    conso_both = mesurer_moyenne(True, True)
    print(f'Temp: {temp:.1f}C, Hum: {hum:.1f}%, consommation BOTH: {conso_both:.2f} mA')

    ecran.clear()
    show_lines(
        ecran,
        [
            'Consommation',
            f'OFF : {repos:.1f} mA',
            f'TEMP: {conso_temp:.1f} mA',
            f'HUM : {conso_hum:.1f} mA',
            f'BOTH: {conso_both:.1f} mA',
            f'T:{temp:.1f}C',
            f'H:{hum:.1f}%',
        ],
    )
    ecran.show()

    sleep(5)  # avant une nouvelle série
    ecran.clear()
    ecran.show()
    sleep(1)
