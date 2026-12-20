"""Activité « Robot KS4034F : évitement d'obstacles ».

Le robot avance à 35 %. Sous 20 cm (SAFE_DISTANCE), il allume ses LED, s'arrête, recule
0,5 s puis tourne à droite 0,7 s. La distance s'affiche sur la console série toutes les
200 ms. Une distance de 0 (pas d'écho) compte comme une voie libre, et sans écho le capteur
redonne sa dernière mesure valide.

Matériel : robot Keyestudio KS4034F (voiture 4 roues) branché sur le connecteur de la
carte STeaMi.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Ctrl-C arrête le robot. Le pilote est
ks4034f.py (avec servo.py), documenté dans sa docstring.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

from ks4034f import KS4034F, LedCount, LedState
from time import sleep

# Initialiser le robot : begin() est appelé dans main().
robot = KS4034F()

# Distance de sécurité en cm
SAFE_DISTANCE = 20


def main():
    if not robot.begin():
        print("Robot KS4034F introuvable (pas de réponse à l'adresse I2C 0x30)")
        return

    print("Démonstration évitement d'obstacles")
    print(f'Distance de sécurité: {SAFE_DISTANCE} cm')
    print('Appuyez sur Ctrl+C pour arrêter\n')

    try:
        while True:
            # Mesurer la distance
            distance = robot.read_ultrasonic()
            print(f'Distance: {distance} cm', end='')

            if distance < SAFE_DISTANCE and distance > 0:
                # Obstacle proche - alerter et éviter
                print(' - OBSTACLE!')

                # Allumer les LEDs en rouge (alerte)
                robot.set_led(LedCount.LEFT, LedState.ON)
                robot.set_led(LedCount.RIGHT, LedState.ON)

                # Arrêter
                robot.stop()
                sleep(0.3)

                # Reculer
                print('  -> Reculer...')
                robot.move_backward(40)
                sleep(0.5)

                # Tourner à droite pour éviter
                print('  -> Tourner...')
                robot.turn_right(50)
                sleep(0.7)

                # Éteindre les LEDs
                robot.set_led(LedCount.LEFT, LedState.OFF)
                robot.set_led(LedCount.RIGHT, LedState.OFF)

            else:
                # Voie libre - avancer
                print(' - OK')
                robot.move_forward(35)

            sleep(0.2)

    except KeyboardInterrupt:
        print("\n\nArrêt demandé par l'utilisateur")

    finally:
        # Éteindre les LEDs et arrêter le robot
        robot.set_led(LedCount.LEFT, LedState.OFF)
        robot.set_led(LedCount.RIGHT, LedState.OFF)
        robot.cleanup()
        print('Robot arrêté proprement')


if __name__ == '__main__':
    main()
