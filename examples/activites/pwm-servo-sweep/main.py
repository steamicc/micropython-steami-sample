"""
Test de servo moteur : balayage (sweep)

Balaie un servomoteur de -90° à +90° par pas de 10°, revient à -90°, puis le
ramène au centre (0°). Chaque angle et son rapport cyclique s'affichent dans la
console.

Câblage du servo : signal sur P0, alimentation 5 V externe, masse reliée au GND
de la carte.

Un servo standard attend une impulsion toutes les 20 ms (50 Hz) : 1 ms pour
-90°, 1,5 ms pour 0° et 2 ms pour +90°, soit un rapport cyclique de 5 % à 10 %.
P0 (PC4) n'a pas de canal de timer : le module servo.py (à copier à côté de ce
fichier) produit les impulsions par interruptions du Timer 2, sur n'importe
quelle broche, comme la bibliothèque Servo d'Arduino.
"""

from time import sleep

from servo import Servo, angle_to_us, PERIOD_US

SERVO_PIN = "P0"  # broche du signal du servo, à changer selon le câblage
STEP_DEGREES = 10
PAUSE_S = 0.3  # entre deux angles


def go_to(servo, angle):
    """Règle le servo sur un angle et l'affiche avec le rapport cyclique."""
    pulse_us = angle_to_us(angle)
    servo.write_us(pulse_us)
    duty = pulse_us * 100 / PERIOD_US
    print(f"  Angle: {angle:4d}° (duty: {duty:.1f}%)")


def main():
    print("=" * 60)
    print("Test de Servo Moteur - Balayage (Sweep)")
    print("=" * 60)
    print("\nConfiguration:")
    print(f"  Pin: {SERVO_PIN}")

    servo = Servo(SERVO_PIN)
    try:
        # La première impulsion est celle de -90°, le départ du balayage.
        go_to(servo, -90)
        print(f"✓ Servo sur {SERVO_PIN} à 50Hz")

        print("\nTest de balayage du servo:")
        print("Le servo va bouger de -90° à +90° puis retour")
        print("Observez le mouvement du servo\n")

        print("Balayage vers la droite (-90° -> +90°)...")
        for angle in range(-90, 91, STEP_DEGREES):
            go_to(servo, angle)
            sleep(PAUSE_S)

        sleep(0.5)

        print("\nBalayage vers la gauche (+90° -> -90°)...")
        for angle in range(90, -91, -STEP_DEGREES):
            go_to(servo, angle)
            sleep(PAUSE_S)

        print("\nRetour au centre (0°)...")
        servo.angle(0)
        sleep(0.5)

        print("\n✓ Test réussi!")
        print(f"  La pin {SERVO_PIN} fonctionne avec le servo logiciel (Timer 2)")
    finally:
        servo.detach()  # plus d'impulsions : le servo se relâche

    print("\n" + "=" * 60)
    print("Test terminé")
    print("=" * 60)


if __name__ == "__main__":
    main()
