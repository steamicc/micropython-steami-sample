"""Activité « Servo : balayage » : un servomoteur de -90° à +90° puis retour, sur P0.

Balaie un servomoteur de -90° à +90° par pas de 10° (une pause de 0,3 s entre deux angles),
revient à -90°, puis le ramène au centre (0°). Chaque angle et son rapport cyclique
s'affichent sur la console série (`mpremote`). Le test tourne une fois ; relancer le
programme, ou appuyer sur RESET, pour le rejouer. Le servo est relâché à la fin (plus
d'impulsions), même si le programme est interrompu.

Câblage :
  Signal       P0 (changer SERVO_BROCHE pour une autre broche)
  Alimentation 5 V externe : le connecteur de la carte ne fournit que du 3,3 V, trop peu
               pour la plupart des servomoteurs
  Masse        le GND du servo et celui de l'alimentation reliés au GND de la carte

Un servo standard attend une impulsion toutes les 20 ms (50 Hz) : 1 ms pour -90°, 1,5 ms
pour 0° et 2 ms pour +90°, soit un rapport cyclique de 5 % à 10 %. P0 (PC4) n'a pas de
canal de timer, et le Timer 1 sert au buzzer : le module servo.py (à copier à côté de ce
fichier) produit les impulsions par interruptions du Timer 2. L'interruption de début de
période lève la broche, une interruption de comparaison la rabaisse après la largeur voulue.
Il marche sur n'importe quelle broche, comme la bibliothèque Servo d'Arduino, et règle
l'impulsion à la microseconde.

Sortie attendue : le rapport cyclique va de 5,0 % à 10,0 %, puis revient.
  Angle :  -90° (rapport cyclique : 5.0 %)
  Angle :  -80° (rapport cyclique : 5.3 %)
  ...
  Angle :   90° (rapport cyclique : 10.0 %)

Dépannage : si le servo ne bouge pas ou tremble, vérifier l'alimentation 5 V (un servo tire
des pointes de courant), la masse commune et le câblage du signal.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme, `servo.py` à côté de `main.py` : `mpremote mount . repl`,
puis `import main` à l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep

from servo import Servo, angle_to_us, PERIOD_US

SERVO_BROCHE = 'P0'  # broche du signal du servo, à changer selon le câblage
PAS_DEGRES = 10
PAUSE_S = 0.3  # entre deux angles


def aller_a(servo, angle):
    """Règle le servo sur un angle et l'affiche avec le rapport cyclique."""
    impulsion_us = angle_to_us(angle)
    servo.write_us(impulsion_us)
    duty = impulsion_us * 100 / PERIOD_US
    print(f'  Angle : {angle:4d}° (rapport cyclique : {duty:.1f} %)')


def main():
    print('=' * 60)
    print('Test de Servo Moteur - Balayage (Sweep)')
    print('=' * 60)
    print('\nConfiguration:')
    print(f'  Broche : {SERVO_BROCHE}')

    servo = Servo(SERVO_BROCHE)
    try:
        # La première impulsion est celle de -90°, le départ du balayage.
        aller_a(servo, -90)
        print(f'✓ Servo sur {SERVO_BROCHE} à 50Hz')

        print('\nTest de balayage du servo:')
        print('Le servo va bouger de -90° à +90° puis retour')
        print('Observez le mouvement du servo\n')

        print('Balayage vers la droite (-90° -> +90°)...')
        for angle in range(-90, 91, PAS_DEGRES):
            aller_a(servo, angle)
            sleep(PAUSE_S)

        sleep(0.5)

        print('\nBalayage vers la gauche (+90° -> -90°)...')
        for angle in range(90, -91, -PAS_DEGRES):
            aller_a(servo, angle)
            sleep(PAUSE_S)

        print('\nRetour au centre (0°)...')
        servo.angle(0)
        sleep(0.5)

        print('\n✓ Test réussi!')
        print(f'  La pin {SERVO_BROCHE} fonctionne avec le servo logiciel (Timer 2)')
    finally:
        servo.detach()  # plus d'impulsions : le servo se relâche

    print('\n' + '=' * 60)
    print('Test terminé')
    print('=' * 60)


if __name__ == '__main__':
    main()
