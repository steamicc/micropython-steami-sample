from pins import *
from time import sleep

# Nombre de mesures pour la consommation
N_MEASURES = 5


def measure_average(n=N_MEASURES, action_before=None, action_after=None, during=None):
    """
    Prend n mesures avec BATTERY.current(), fait la moyenne
    action_before: fonction optionnelle à exécuter avant la série de mesures
    action_after: fonction optionnelle à exécuter après la série de mesures
    during: fonction optionnelle exécutée avant chaque mesure (le capteur
            est lu pendant toute la fenêtre de mesure)
    """
    values = []
    if action_before:
        action_before()
        sleep(2)  # temps pour stabiliser

    for _ in range(n):
        if during:
            during()
        val = -BATTERY.current()  # négatif en décharge : consommation positive
        values.append(val)
        sleep(0.5)  # délai entre mesures

    if action_after:
        action_after()

    return sum(values) / len(values) if values else 0


# Fonctions d'accès capteur
def read_temp():
    return TEMPERATURE.read()


def read_hum():
    return HUMIDITY.read()


def read_temp_hum():
    return TEMPERATURE.read(), HUMIDITY.read()


# Boucle principale
while True:
    print("================================")

    # 1. Consommation capteur inactif
    curr_idle = measure_average()
    print(f"Consommation capteur OFF: {curr_idle:.2f} mA")

    sleep(1)  # pause entre mesures

    # 2. Consommation capteur Température seule
    curr_temp = measure_average(during=read_temp)
    temp = read_temp()
    print(f"Temp: {temp:.1f}C, consommation TEMP: {curr_temp:.2f} mA")

    sleep(1)  # pause entre mesures

    # 3. Consommation capteur Humidité seule
    curr_hum = measure_average(during=read_hum)
    hum = read_hum()
    print(f"Hum: {hum:.1f}%, consommation HUM: {curr_hum:.2f} mA")

    sleep(1)  # pause entre mesures

    # 4. Consommation capteur Temp + Hum
    curr_both = measure_average(during=read_temp_hum)
    temp, hum = read_temp_hum()
    print(f"Temp: {temp:.1f}C, Hum: {hum:.1f}%, consommation BOTH: {curr_both:.2f} mA")

    # Affichage OLED
    SCREEN.clear()
    show_lines(
        [
            "Consommation",
            f"OFF : {curr_idle:.1f} mA",
            f"TEMP: {curr_temp:.1f} mA",
            f"HUM : {curr_hum:.1f} mA",
            f"BOTH: {curr_both:.1f} mA",
            f"T:{temp:.1f}C",
            f"H:{hum:.1f}%",
        ]
    )
    SCREEN.show()

    # Pause avant nouvelle boucle
    sleep(5)
    SCREEN.clear()
    SCREEN.show()
    sleep(1)
