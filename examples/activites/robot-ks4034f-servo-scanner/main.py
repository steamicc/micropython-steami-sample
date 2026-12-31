"""Activité « Robot KS4034F : radar à ultrason ».

Le servo tourne le capteur de -90° à +90° (7 angles) ; la console série montre un
histogramme des distances. Le robot pivote vers l'angle le plus dégagé puis avance 2 s ; si
tout est à moins de 30 cm, il recule et tourne. Les LED du robot montrent la direction
choisie. En cas d'égalité, la première direction (la plus à gauche) est choisie. Le pivot
est estimé au temps (1 s pour 90° à 50 %).

Matériel : robot Keyestudio KS4034F (voiture 4 roues) branché sur le connecteur de la
carte STeaMi.
Le servo de la tourelle est sur P0, piloté en logiciel par servo.py (Timer 2).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Ctrl-C arrête le robot. Le pilote est
ks4034f.py (avec servo.py), documenté dans sa docstring.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

from ks4034f import KS4034F, LedCount, LedState
from time import sleep

# Initialiser le robot : begin() est appelé dans main().
robot = KS4034F()

# Paramètres de scan
SCAN_ANGLES = [-90, -60, -30, 0, 30, 60, 90]
MIN_SAFE_DISTANCE = 30  # cm


def scanner_environnement():
    """
    Scanne l'environnement et retourne les distances à chaque angle
    Returns: dict {angle: distance}
    """
    distances = {}

    print('\n--- Scan en cours ---')
    for angle in SCAN_ANGLES:
        robot.set_servo_angle(angle)
        sleep(0.3)  # Attendre que le servo se positionne

        distance = robot.read_ultrasonic()
        distances[angle] = distance

        # Visualisation simple
        bars = '=' * min(distance // 2, 50)
        print(f'  {angle:4d}°: {distance:3d}cm {bars}')

    # Retour au centre
    robot.set_servo_angle(0)
    sleep(0.3)

    return distances


def meilleure_direction(distances):
    """
    Trouve la meilleure direction (la plus dégagée)
    Returns: angle de la meilleure direction
    """
    # Trouver l'angle avec la plus grande distance ; à égalité, le premier de SCAN_ANGLES
    best_angle = max(SCAN_ANGLES, key=distances.get)
    best_distance = distances[best_angle]

    print(f'\nMeilleure direction: {best_angle}° ({best_distance}cm)')

    return best_angle, best_distance


def tourner_vers(target_angle):
    """
    Tourne le robot vers l'angle cible
    """
    if target_angle < -10:
        # Tourner à gauche
        print(f'Tourner à gauche vers {target_angle}°')
        turn_time = abs(target_angle) / 90  # Proportion de 90°
        robot.turn_left(50)
        sleep(turn_time)
        robot.stop()

    elif target_angle > 10:
        # Tourner à droite
        print(f'Tourner à droite vers {target_angle}°')
        turn_time = abs(target_angle) / 90
        robot.turn_right(50)
        sleep(turn_time)
        robot.stop()

    else:
        # Continuer tout droit
        print('Continuer tout droit')


def main():
    if not robot.begin():
        print("Robot KS4034F introuvable (pas de réponse à l'adresse I2C 0x30)")
        return

    print('Démonstration scanner ultrason')
    print('Le robot scanne son environnement et évite les obstacles')
    print('Appuyez sur Ctrl+C pour arrêter\n')

    try:
        # Clignoter les LEDs pour indiquer le démarrage
        for _ in range(3):
            robot.set_led(LedCount.LEFT, LedState.ON)
            robot.set_led(LedCount.RIGHT, LedState.ON)
            sleep(0.2)
            robot.set_led(LedCount.LEFT, LedState.OFF)
            robot.set_led(LedCount.RIGHT, LedState.OFF)
            sleep(0.2)

        cycle = 0
        while True:
            cycle += 1
            print(f'\n{"=" * 50}')
            print(f'Cycle {cycle}')
            print(f'{"=" * 50}')

            # Scanner l'environnement
            distances = scanner_environnement()

            # Trouver la meilleure direction
            best_angle, best_distance = meilleure_direction(distances)

            # Décider de l'action
            if best_distance < MIN_SAFE_DISTANCE:
                # Tout est bloqué - reculer et rescanner
                print(f'\nObstacles partout (< {MIN_SAFE_DISTANCE}cm)')
                print('Action: Reculer et tourner')

                robot.set_led(LedCount.LEFT, LedState.ON)
                robot.set_led(LedCount.RIGHT, LedState.ON)

                robot.move_backward(40)
                sleep(1)
                robot.turn_right(50)
                sleep(1)
                robot.stop()

                robot.set_led(LedCount.LEFT, LedState.OFF)
                robot.set_led(LedCount.RIGHT, LedState.OFF)

            else:
                # Voie dégagée - tourner vers la meilleure direction et avancer
                print(f'\nVoie dégagée à {best_angle}°')

                # Indiquer la direction avec les LEDs
                if best_angle < 0:
                    robot.set_led(LedCount.LEFT, LedState.ON)
                    robot.set_led(LedCount.RIGHT, LedState.OFF)
                elif best_angle > 0:
                    robot.set_led(LedCount.LEFT, LedState.OFF)
                    robot.set_led(LedCount.RIGHT, LedState.ON)
                else:
                    robot.set_led(LedCount.LEFT, LedState.OFF)
                    robot.set_led(LedCount.RIGHT, LedState.OFF)

                # Tourner vers la meilleure direction
                tourner_vers(best_angle)

                # Avancer
                print('Action: Avancer')
                robot.move_forward(40)
                sleep(2)
                robot.stop()

                robot.set_led(LedCount.LEFT, LedState.OFF)
                robot.set_led(LedCount.RIGHT, LedState.OFF)

            sleep(0.5)

    except KeyboardInterrupt:
        print("\n\nArrêt demandé par l'utilisateur")

    finally:
        # Retourner le servo au centre et tout éteindre
        robot.set_servo_angle(0)
        robot.set_led(LedCount.LEFT, LedState.OFF)
        robot.set_led(LedCount.RIGHT, LedState.OFF)
        robot.cleanup()
        print('Robot arrêté proprement')


main()
