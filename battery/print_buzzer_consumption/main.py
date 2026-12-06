from pins import *
from steami import tone, no_tone

# Nombre de mesures par test
N_MEASURES = 10


# --- Fonction de mesure moyenne ---
def measure_average(n=N_MEASURES, action_before=None, action_after=None):
    values = []
    if action_before:
        action_before()
        sleep(2)  # temps de stabilisation

    for _ in range(n):
        val = -BATTERY.current()  # négatif en décharge : consommation positive
        values.append(val)
        sleep(0.5)

    if action_after:
        action_after()

    return sum(values) / len(values) if values else 0


# --- Mesure de consommation du buzzer ---
# steami.tone() est matériel (PWM) et ne bloque pas : le son dure pendant toute
# la fenêtre de mesure (stabilisation comprise), jusqu'à no_tone().
def measure_buzzer(freq):
    return measure_average(action_before=lambda: tone(freq), action_after=no_tone)


# --- Boucle principale ---
def run_buzzer_tests():
    freqs = [200, 500, 1000, 2000, 4000]  # fréquences Hz à tester

    print("==== Mesure consommation buzzer ====")

    # Mesure témoin (buzzer éteint)
    current_temoin = measure_average()
    print(f"Conso témoin (buzzer OFF): {current_temoin:.2f} mA")

    for f in freqs:
        current = measure_buzzer(f)
        print(f"Freq: {f} Hz | Conso: {current:.2f} mA | Diff: {current - current_temoin:.2f} mA")

        # Affichage OLED
        SCREEN.clear()
        show_lines(
            [
                f"Freq : {f}Hz",
                f"Conso: {current:.1f}mA",
                f"Diff : {current - current_temoin:.1f}mA",
            ]
        )
        SCREEN.show()
        sleep(2)

        # Effacer l'écran avant le test suivant
        SCREEN.clear()
        SCREEN.show()
        sleep(1)

    print("==== Fin des mesures ====")


# Lance les tests
run_buzzer_tests()
