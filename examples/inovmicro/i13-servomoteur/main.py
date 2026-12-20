"""Fiche I-Novmicro : animer avec un servomoteur.

D'après la fiche Animer avec un servomoteur du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Fait aller un servomoteur d'une butée à l'autre, avec une pause d'une seconde à chaque bout, sans
fin (Ctrl-C pour arrêter) : -90°, puis +90°, puis -90°... Chaque angle s'écrit sur la console
série (`mpremote`). À l'arrêt, le servo revient au centre (0°) puis est relâché (plus
d'impulsions). Sans le montage, le programme tourne sans erreur.

Contrairement à la fiche d'origine, l'angle va de -90° à +90° (la fiche donnait 0° à 180°) et
l'impulsion va de 0,6 ms à 2,5 ms, soit `1550 + angle * 950 / 90` microsecondes, au lieu de 1 à
2 ms : c'est la course du servo des blocs Vittascience de STeaMi.

Matériel : un servomoteur (par exemple SG90) dont :
  fil de signal      sur P10 (sortie PWM à 50 Hz)
  fil d'alimentation sur une alimentation externe de 5 V (par exemple un boîtier de 4 piles AA)
  fil de masse       à la masse de l'alimentation, elle-même reliée au GND de la carte
Le connecteur de la carte ne fournit que du 3,3 V : le servo ne s'alimente pas dessus. La masse
commune est indispensable, sans elle le servo tremble ou ne bouge pas. Même montage sur toutes
les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . repl`, puis `import main` à l'invite.
Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from machine import PWM, Pin

PERIODE_US = 20000  # 50 Hz
PAUSE = 1000  # millisecondes à chaque butée

servo = PWM(Pin('P10'), freq=50, duty_u16=0)


def regler_servo(angle):
    """Place le bras du servo à l'angle demandé (-90 à +90 degrés)."""
    angle = max(-90, min(90, angle))
    impulsion_us = 1550 + angle * 950 / 90
    servo.duty_u16(int(impulsion_us * 65535 / PERIODE_US))
    print(angle)


try:
    while True:
        regler_servo(-90)
        sleep_ms(PAUSE)
        regler_servo(90)
        sleep_ms(PAUSE)
finally:
    try:
        regler_servo(0)
        sleep_ms(500)  # le temps d'arriver au centre
    finally:
        servo.duty_u16(0)  # relâché même si un second Ctrl-C coupe l'attente
