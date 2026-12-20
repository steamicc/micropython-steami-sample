"""Activité « Robot KS4034F : déplacements de base ».

Le robot avance 2 s, recule 2 s, tourne à gauche 1 s puis à droite 1 s, à 50 % de vitesse,
avec un arrêt de 1 s entre chaque mouvement. La démonstration se fait une fois ; la
console série (`mpremote`) affiche chaque étape.

Matériel : robot Keyestudio KS4034F (voiture 4 roues) branché sur le connecteur de la
carte STeaMi.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-C arrête le programme, Ctrl-] quitte mpremote. Ctrl-C arrête le robot. Le pilote est
ks4034f.py (avec servo.py), documenté dans sa docstring.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

from ks4034f import KS4034F
from time import sleep

# Initialiser le robot : begin() est appelé dans main().
robot = KS4034F()


def main():
    if not robot.begin():
        print("Robot KS4034F introuvable (pas de réponse à l'adresse I2C 0x30)")
        return

    print('Démonstration simple du robot KS4034F')

    try:
        # Avancer pendant 2 secondes
        print('Avancer...')
        robot.move_forward(50)
        sleep(2)

        # Arrêt
        print('Arrêt...')
        robot.stop()
        sleep(1)

        # Reculer pendant 2 secondes
        print('Reculer...')
        robot.move_backward(50)
        sleep(2)

        # Arrêt
        print('Arrêt...')
        robot.stop()
        sleep(1)

        # Tourner à gauche pendant 1 seconde
        print('Tourner à gauche...')
        robot.turn_left(50)
        sleep(1)

        # Arrêt
        print('Arrêt...')
        robot.stop()
        sleep(1)

        # Tourner à droite pendant 1 seconde
        print('Tourner à droite...')
        robot.turn_right(50)
        sleep(1)

        # Arrêt final
        print('Arrêt final...')
        robot.stop()

        print('Démonstration terminée!')

    except KeyboardInterrupt:
        print("\nInterruption par l'utilisateur")

    finally:
        # Toujours arrêter le robot à la fin
        robot.cleanup()


if __name__ == '__main__':
    main()
