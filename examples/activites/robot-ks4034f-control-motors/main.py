"""Activité « Robot KS4034F : test des 4 moteurs ».

Chaque moteur tourne 1 s en avant puis 1 s en arrière à 25 %, un par un (avant-droit M1,
avant-gauche M2, arrière-droit M3, arrière-gauche M4), puis le robot s'arrête. Utile
pour vérifier le câblage et le sens de rotation de chaque roue.

Matériel : robot Keyestudio KS4034F (voiture 4 roues) branché sur le connecteur de la
carte STeaMi.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Ctrl-C arrête le robot. Le pilote est
ks4034f.py (avec servo.py), documenté dans sa docstring.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

from ks4034f import KS4034F, MotorPosition, MotorDirection
from time import sleep

# Initialiser le robot : begin() est appelé dans main().
robot = KS4034F()


def main():
    if not robot.begin():
        print("Robot KS4034F introuvable (pas de réponse à l'adresse I2C 0x30)")
        return

    print('Test des 4 moteurs du robot KS4034F')

    # Test moteur Avant-Droit (M1)
    print('\n1. Test Moteur Avant-Droit (UPPER_RIGHT)')
    robot.motor(MotorPosition.UPPER_RIGHT, MotorDirection.FORWARD, 25)
    sleep(1)
    robot.motor(MotorPosition.UPPER_RIGHT, MotorDirection.BACK, 25)
    sleep(1)
    robot.stop()

    # Test moteur Avant-Gauche (M2)
    print('\n2. Test Moteur Avant-Gauche (UPPER_LEFT)')
    robot.motor(MotorPosition.UPPER_LEFT, MotorDirection.FORWARD, 25)
    sleep(1)
    robot.motor(MotorPosition.UPPER_LEFT, MotorDirection.BACK, 25)
    sleep(1)
    robot.stop()

    # Test moteur Arrière-Droit (M3)
    print('\n3. Test Moteur Arrière-Droit (LOWER_RIGHT)')
    robot.motor(MotorPosition.LOWER_RIGHT, MotorDirection.FORWARD, 25)
    sleep(1)
    robot.motor(MotorPosition.LOWER_RIGHT, MotorDirection.BACK, 25)
    sleep(1)
    robot.stop()

    # Test moteur Arrière-Gauche (M4)
    print('\n4. Test Moteur Arrière-Gauche (LOWER_LEFT)')
    robot.motor(MotorPosition.LOWER_LEFT, MotorDirection.FORWARD, 25)
    sleep(1)
    robot.motor(MotorPosition.LOWER_LEFT, MotorDirection.BACK, 25)
    sleep(1)

    robot.stop()
    print('\nTest terminé - Tous les moteurs arrêtés')

    robot.cleanup()


if __name__ == '__main__':
    main()
