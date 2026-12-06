"""
Servo logiciel pour la carte STeaMi, équivalent MicroPython de la bibliothèque Servo
d'Arduino : il pilote un servo de loisir depuis n'importe quelle broche, avec ou sans
canal de timer.

Le Timer 2 tourne à 50 Hz. Son interruption de mise à jour monte la broche au début de
chaque période de 20 ms, et une interruption de comparaison de sortie sur le canal 1 la
baisse après la largeur d'impulsion (1000 us à -90 degrés, 1500 us à 0, 2000 us à +90). Le
Timer 1 reste au buzzer (steami.tone). La latence des interruptions ajoute quelques
microsecondes de gigue, bien en dessous de ce qu'un servo de loisir distingue.

Module commun : la version de référence est dans `modules/`, chaque exemple en garde une
copie (voir `modules/README.md`).

Utilisation :
    from servo import Servo
    servo = Servo("P0")
    servo.angle(45)        # ou servo.write_us(1750)
    servo.detach()         # arrête les impulsions : le servo n'est plus tenu
"""

from pyb import Pin, Timer

FREQ_HZ = 50  # la trame standard d'un servo : une impulsion toutes les 20 ms
PERIOD_US = 1_000_000 // FREQ_HZ
MIN_US = 1000
MAX_US = 2000


def angle_to_us(angle):
    """Largeur d'impulsion en microsecondes pour un angle de -90 à +90 degrés."""
    angle = max(-90, min(90, angle))
    return 1500 + angle * 500 // 90


class Servo:
    def __init__(self, pin, timer_id=2):
        self._pin = Pin(pin, Pin.OUT_PP, value=0)
        self._timer_id = timer_id
        self._timer = None
        self._channel = None
        self._ticks_per_us = 0
        self._compare = 0

    # Gestionnaires d'interruption : ni allocation, ni flottant.
    def _rise(self, _timer):
        self._pin.value(1)
        # Une nouvelle largeur prend effet ici, au début d'une période : changer la valeur
        # de comparaison en cours d'impulsion pourrait manquer le front descendant pendant
        # toute une trame.
        self._channel.compare(self._compare)

    def _fall(self, _timer):
        self._pin.value(0)

    def write_us(self, pulse_us):
        """Fixe la largeur d'impulsion, bornée à 1000-2000 us. Démarre les impulsions au premier appel."""
        pulse_us = max(MIN_US, min(MAX_US, int(pulse_us)))
        if self._timer is None:
            # La première valeur de comparaison demande la cadence du timer.
            self._timer = Timer(self._timer_id, freq=FREQ_HZ)
            self._ticks_per_us = (self._timer.period() + 1) / PERIOD_US
            self._compare = int(pulse_us * self._ticks_per_us)
            self._channel = self._timer.channel(
                1, Timer.OC_TIMING, compare=self._compare, callback=self._fall
            )
            self._timer.callback(self._rise)
        else:
            self._compare = int(pulse_us * self._ticks_per_us)

    def angle(self, angle):
        """Va à un angle de -90 à +90 degrés."""
        self.write_us(angle_to_us(angle))

    def detach(self):
        """Arrête les impulsions et libère le timer : le servo ne tient plus sa position."""
        if self._timer is not None:
            self._timer.callback(None)
            self._timer.deinit()
            self._timer = None
            self._channel = None
        self._pin.value(0)
