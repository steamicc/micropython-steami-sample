"""Activité « Robot KS4034F : banc de test complet ».

Teste toutes les fonctions du robot : moteurs, mouvements, LED, servo, capteurs de ligne,
ultrason, et deux démonstrations (évitement d'obstacles, suivi de ligne), 20 s chacune.
Au démarrage, `run_all_tests()` enchaîne les six tests (moteurs, mouvements, LED, servo,
capteurs de ligne, ultrason), environ 45 secondes en tout, sans les démos. Pour lancer un
test ou une démo seul, importer le programme dans le REPL et appeler les fonctions :
tester_moteurs(robot), tester_mouvements(robot),
tester_leds(robot), tester_servo(robot), tester_suivi_ligne(robot),
tester_ultrason(robot), demo_evitement(robot), demo_suivi_ligne(robot).

Le servo seul (sans robot) s'essaie avec servo.py : `Servo("P0").angle(0)`. Ce programme
écrit aussi sur le bus I2C du robot (cleanup() arrête les moteurs) et échoue sans lui.

Matériel : robot Keyestudio KS4034F (voiture 4 roues) branché sur le connecteur de la
carte STeaMi.
Le servo de la tourelle est sur P0, piloté en logiciel par servo.py (Timer 2).

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `from main import *` et
`main()` à l'invite.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Ctrl-C arrête le robot. Le pilote est
ks4034f.py (avec servo.py), documenté dans sa docstring.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

from ks4034f import KS4034F, MotorPosition, MotorDirection, LineTrackingSensor, LedCount, LedState
from time import sleep


def tester_moteurs(robot):
    """Test des moteurs individuels"""
    print('Test des moteurs individuels...')

    positions = [
        ('Avant-Gauche', MotorPosition.UPPER_LEFT),
        ('Arrière-Gauche', MotorPosition.LOWER_LEFT),
        ('Avant-Droit', MotorPosition.UPPER_RIGHT),
        ('Arrière-Droit', MotorPosition.LOWER_RIGHT),
    ]

    try:
        for name, pos in positions:
            print(f'Moteur {name} - Avant')
            robot.motor(pos, MotorDirection.FORWARD, 50)
            sleep(1)

            print(f'Moteur {name} - Arrière')
            robot.motor(pos, MotorDirection.BACK, 50)
            sleep(1)

            robot.stop()
            sleep(0.5)
    finally:
        robot.stop()  # même après Ctrl-C


def tester_mouvements(robot):
    """Test des mouvements de base"""
    print('\nTest des mouvements de base...')

    movements = [
        ('Avancer', robot.move_forward),
        ('Reculer', robot.move_backward),
        ('Tourner à gauche', robot.turn_left),
        ('Tourner à droite', robot.turn_right),
    ]

    try:
        for name, func in movements:
            print(f'{name}...')
            func(50)
            sleep(2)
            robot.stop()
            sleep(1)
    finally:
        robot.stop()  # même après Ctrl-C


def tester_leds(robot):
    """Test des LEDs colorées"""
    print('\nTest des LEDs...')

    leds = [('LED Gauche', LedCount.LEFT), ('LED Droite', LedCount.RIGHT)]

    for name, led in leds:
        print(f'{name} - ON')
        robot.set_led(led, LedState.ON)
        sleep(1)

        print(f'{name} - OFF')
        robot.set_led(led, LedState.OFF)
        sleep(0.5)

    # Allumer les deux en même temps
    print('Les deux LEDs - ON')
    robot.set_led(LedCount.LEFT, LedState.ON)
    robot.set_led(LedCount.RIGHT, LedState.ON)
    sleep(1)

    # Éteindre les deux
    print('Les deux LEDs - OFF')
    robot.set_led(LedCount.LEFT, LedState.OFF)
    robot.set_led(LedCount.RIGHT, LedState.OFF)


def tester_servo(robot):
    """Test du servo moteur"""
    print('\nTest du servo...')

    angles = [-90, -45, 0, 45, 90, 0]

    for angle in angles:
        print(f'Angle: {angle}°')
        robot.set_servo_angle(angle)
        sleep(1)


def tester_suivi_ligne(robot):
    """Test des capteurs de suivi de ligne"""
    print('\nTest des capteurs de ligne (10 lectures)...')

    sensors = [
        ('Gauche', LineTrackingSensor.LEFT),
        ('Centre', LineTrackingSensor.CENTER),
        ('Droit', LineTrackingSensor.RIGHT),
    ]

    for i in range(10):
        print(f'\nLecture {i + 1}:')
        for name, sensor in sensors:
            value = robot.read_line_sensor(sensor)
            state = 'Ligne noire' if value == 0 else 'Blanc'
            print(f'  {name}: {state} ({value})')
        sleep(0.5)


def tester_ultrason(robot):
    """Test du capteur ultrason"""
    print('\nTest du capteur ultrason (10 mesures)...')

    for i in range(10):
        distance = robot.read_ultrasonic()
        print(f'Distance {i + 1}: {distance} cm')
        sleep(0.5)


def demo_evitement(robot):
    """Démonstration d'évitement d'obstacles"""
    print("\nDémonstration évitement d'obstacles (20 secondes)...")
    print('Le robot avance et évite les obstacles')

    iterations = 0
    max_iterations = 40  # Environ 20 secondes à 0.5s par itération

    try:
        while iterations < max_iterations:
            distance = robot.read_ultrasonic()
            print(f'Distance: {distance} cm')

            if distance < 20 and distance > 0:  # Obstacle détecté
                print('Obstacle! Reculer et tourner...')
                robot.move_backward(40)
                sleep(0.5)
                robot.turn_right(50)
                sleep(0.8)
            else:
                print('Voie libre, avancer...')
                robot.move_forward(40)

            sleep(0.5)
            iterations += 1
        print('Démonstration terminée')
    finally:
        robot.stop()  # même après Ctrl-C


def demo_suivi_ligne(robot):
    """Démonstration de suivi de ligne"""
    print('\nDémonstration suivi de ligne (20 secondes)...')
    print('Le robot suit une ligne noire')

    iterations = 0
    max_iterations = 200  # Environ 20 secondes à 0,1 s par itération

    try:
        while iterations < max_iterations:
            left = robot.read_line_sensor(LineTrackingSensor.LEFT)
            center = robot.read_line_sensor(LineTrackingSensor.CENTER)
            right = robot.read_line_sensor(LineTrackingSensor.RIGHT)

            print(f'Capteurs - G:{left} C:{center} D:{right}')

            if center == 0:  # Ligne au centre
                print('Ligne au centre - Avancer')
                robot.move_forward(30)
            elif left == 0:  # Ligne à gauche
                print('Ligne à gauche - Tourner à gauche')
                robot.turn_left(25)
            elif right == 0:  # Ligne à droite
                print('Ligne à droite - Tourner à droite')
                robot.turn_right(25)
            else:  # Pas de ligne détectée
                print('Pas de ligne - Arrêt')
                robot.stop()

            sleep(0.1)
            iterations += 1
        print('Démonstration terminée')
    finally:
        robot.stop()  # même après Ctrl-C


def main():
    """Programme principal"""
    print('=== Test complet du robot KS4034F ===\n')
    print('Ce fichier est conçu pour être utilisé de manière interactive.')
    print('\nPour utiliser dans le REPL:')
    print('>>> from main import *')
    print('>>> robot = KS4034F()')
    print('>>> robot.begin()  # arrête les moteurs, False si le robot ne répond pas')
    print('\nPuis appelez les fonctions de test:')
    print('>>> tester_moteurs(robot)')
    print('>>> tester_mouvements(robot)')
    print('>>> tester_leds(robot)')
    print('>>> tester_servo(robot)')
    print('>>> tester_suivi_ligne(robot)')
    print('>>> tester_ultrason(robot)')
    print('>>> demo_evitement(robot)')
    print('>>> demo_suivi_ligne(robot)')
    print('>>> run_all_tests(robot)  # Tous les tests sauf démos')
    print("\nN'oubliez pas d'appeler robot.cleanup() à la fin!")
    print('\n' + '=' * 50)
    print('Exécution automatique: Tous les tests de base')
    print('=' * 50 + '\n')

    # Initialiser le robot
    robot = KS4034F()
    if not robot.begin():
        print("Robot KS4034F introuvable (pas de réponse à l'adresse I2C 0x30)")
        return

    try:
        # Exécuter automatiquement tous les tests de base
        run_all_tests(robot)

    except KeyboardInterrupt:
        print("\nInterruption par l'utilisateur")
    except Exception as e:
        print(f'\nErreur: {e}')
        import sys

        sys.print_exception(e)
    finally:
        # Toujours nettoyer à la fin
        robot.cleanup()
        print('\nNettoyage terminé')


def run_all_tests(robot):
    """Exécute tous les tests (sans les démos)"""
    # Chaque test arrête les moteurs avant de rendre la main ; stop() entre deux tests
    # par sécurité.
    for test in (
        tester_moteurs,
        tester_mouvements,
        tester_leds,
        tester_servo,
        tester_suivi_ligne,
        tester_ultrason,
    ):
        test(robot)
        robot.stop()


# Point d'entrée
if __name__ == '__main__':
    main()
