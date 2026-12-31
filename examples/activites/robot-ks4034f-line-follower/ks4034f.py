"""Pilote du robot Keyestudio KS4034F (voiture 4 roues pour micro:bit) branché sur le
connecteur de la carte STeaMi.

Module commun : la version de référence est dans `modules/`, chaque exemple en garde une
copie (voir `modules/README.md`). Copier `ks4034f.py` et `servo.py` sur la carte (ou
monter le dossier avec `mpremote soft-reset mount .`).

Licence GPL-3.0-or-later, comme le reste du dépôt. Écrit en s'inspirant de la bibliothèque
MakeCode de Keyestudio, citée en référence : ce code s'en inspire, ce n'en est pas un
portage. Différences : une syntaxe Python (méthodes plutôt que fonctions globales), des
classes de constantes plutôt que des énumérations TypeScript, une méthode `cleanup()` pour
libérer les ressources et des broches configurables à la création.

Utilisation de base :

    from ks4034f import KS4034F

    def main():
        robot = KS4034F()
        if not robot.begin():  # arrête les moteurs ; False si le robot ne répond pas
            return  # pas de SystemExit : il redémarre la carte
        try:
            robot.move_forward(50)  # vitesse de 0 à 100 %
            robot.turn_left(50)
        finally:
            robot.cleanup()  # arrête les moteurs et le servo : toujours l'appeler à la fin

    main()

Moteurs : `motor(position, direction, speed)` commande un moteur
(`MotorPosition.UPPER_LEFT` M2 avant-gauche, `LOWER_LEFT` M4 arrière-gauche, `UPPER_RIGHT`
M1 avant-droit, `LOWER_RIGHT` M3 arrière-droit ; `MotorDirection.FORWARD` ou `BACK`).
`move_forward`, `move_backward`, `turn_left` et `turn_right` (rotation sur place) prennent
une vitesse de 0 à 100 %, `stop()` arrête tout.

LED colorées : `set_led(LedCount.LEFT ou RIGHT, LedState.ON ou OFF)`. LedState.ON vaut 255
(la valeur 4095 d'une ancienne version dépassait un octet), comme dans le pilote Arduino.

Servo de la tourelle : `set_servo_angle(angle)`, de -90 à 90 degrés (0 au centre, 90 à
droite, -90 à gauche). Il est sur P0. P0 (PC4) n'a pas de canal de timer : le module
`servo.py` produit les impulsions (1 à 2 ms toutes les 20 ms) par interruptions du
Timer 2, comme la bibliothèque `Servo` d'Arduino. Le Timer 1 reste au buzzer.

Capteur à ultrason : `read_ultrasonic()` renvoie la distance en centimètres (0 si aucun
écho ; sans écho, la dernière mesure valide est redonnée).

Capteurs de suivi de ligne : `read_line_sensor(LineTrackingSensor.LEFT, CENTER ou RIGHT)`
renvoie 0 sur une ligne noire et 1 sur du blanc.

Communication : un contrôleur STC15, à l'adresse I2C 0x30 du bus externe (nommé
`I2C("I2CEXT")`, l'I2C3), pilote les moteurs et les LED. Une écriture est un couple
(registre, valeur).
  Moteur           Position        Registre A  Registre B
  M1               avant-droit     0x01        0x02
  M2               avant-gauche    0x03        0x04
  M3               arrière-droit   0x05        0x06
  M4               arrière-gauche  0x07        0x08
  LED gauche : registre 0x09 ; LED droite : registre 0x0A.

Broches par défaut (paramètres de `KS4034F(...)`, à changer si le câblage diffère) :
  servo_pin P0, trig_pin P15 et echo_pin P16 (ultrason), line_left_pin P3,
  line_center_pin P4 et line_right_pin P10 (suivi de ligne).

Exemples : robot-ks4034f-simple (déplacements), robot-ks4034f-control-motors (les 4 moteurs
un par un), robot-ks4034f-ultrasonic (évitement d'obstacles), robot-ks4034f-line-follower
(suivi de ligne), robot-ks4034f-servo-scanner (radar à ultrason) et robot-ks4034f-complete
(banc de test complet).
"""

from machine import I2C
from pyb import Pin
from time import sleep_us, ticks_us, ticks_diff

from servo import Servo


class MotorPosition:
    """Position des moteurs sur le robot"""

    UPPER_LEFT = 0
    LOWER_LEFT = 1
    UPPER_RIGHT = 2
    LOWER_RIGHT = 3


class MotorDirection:
    """Direction de rotation des moteurs"""

    FORWARD = 0
    BACK = 1


class LineTrackingSensor:
    """Position des capteurs de suivi de ligne"""

    LEFT = 0
    CENTER = 1
    RIGHT = 2


class LedCount:
    """Identifiants des LEDs colorées"""

    LEFT = 0x09
    RIGHT = 0x0A


class LedState:
    """États des LEDs"""

    ON = 255  # un octet : 4095 levait une ValueError
    OFF = 0


class Colors:
    """Couleurs prédéfinies (RGB en format 24-bit)"""

    RED = 0xFF0000
    ORANGE = 0xFFA500
    YELLOW = 0xFFFF00
    GREEN = 0x00FF00
    BLUE = 0x0000FF
    INDIGO = 0x4B0082
    VIOLET = 0x8A2BE2
    PURPLE = 0xFF00FF
    WHITE = 0xFFFFFF
    BLACK = 0x000000


class KS4034F:
    """
    Classe principale pour contrôler le robot Keyestudio KS4034F
    """

    STC15_ADDRESS = 0x30  # Adresse I2C du contrôleur

    # Mapping des registres des moteurs
    MOTOR_REGISTERS = {
        MotorPosition.UPPER_RIGHT: (0x01, 0x02),  # M1A, M1B
        MotorPosition.UPPER_LEFT: (0x03, 0x04),  # M2A, M2B
        MotorPosition.LOWER_RIGHT: (0x05, 0x06),  # M3A, M3B
        MotorPosition.LOWER_LEFT: (0x07, 0x08),  # M4A, M4B
    }

    def __init__(
        self,
        i2c_bus='I2CEXT',
        servo_pin='P0',
        trig_pin='P15',
        echo_pin='P16',
        line_left_pin='P3',
        line_center_pin='P4',
        line_right_pin='P10',
    ):
        """
        Initialise le robot KS4034F

        Args:
            i2c_bus: Bus I2C (par défaut "I2CEXT", le bus externe I2C3)
            servo_pin: Pin du servo moteur (par défaut P0)
            trig_pin: Pin trigger du capteur ultrason (par défaut 15)
            echo_pin: Pin echo du capteur ultrason (par défaut 16)
            line_left_pin: Pin du capteur de ligne gauche (par défaut 3)
            line_center_pin: Pin du capteur de ligne central (par défaut 4)
            line_right_pin: Pin du capteur de ligne droit (par défaut 10)
        """
        # Initialisation I2C
        self.i2c = I2C(i2c_bus)

        # Servo de la tourelle : P0 (PC4) n'a pas de canal de timer, le module
        # servo.py produit les impulsions par interruptions (Timer 2), comme la
        # bibliothèque Servo d'Arduino. Les impulsions démarrent au premier angle.
        self.servo_pin = servo_pin
        self.servo = Servo(servo_pin)

        # Initialisation capteur ultrason
        self.trig = Pin(trig_pin, Pin.OUT_PP)
        self.echo = Pin(echo_pin, Pin.IN)
        self.last_ultrasonic_time = 0

        # Initialisation capteurs de ligne
        self.line_sensors = {
            LineTrackingSensor.LEFT: Pin(line_left_pin, Pin.IN),
            LineTrackingSensor.CENTER: Pin(line_center_pin, Pin.IN),
            LineTrackingSensor.RIGHT: Pin(line_right_pin, Pin.IN),
        }

    def begin(self):
        """
        Arrête les moteurs et dit si le contrôleur STC15 répond

        Le STC15 garde la dernière consigne après un reset de la carte : begin() arrête les
        moteurs au démarrage. Équivalent de `bool begin()` du pilote Arduino.

        Returns:
            True si le STC15 répond, False sinon (robot absent ou éteint)
        """
        try:
            self.stop()
        except OSError:
            return False
        return True

    def _i2c_write(self, reg, value):
        """
        Écrit une valeur dans un registre I2C

        Args:
            reg: Registre à écrire
            value: Valeur à écrire (0-255)
        """
        buf = bytearray([reg, value])
        self.i2c.writeto(self.STC15_ADDRESS, buf)

    def motor(self, position, direction, speed):
        """
        Contrôle un moteur individuel

        Args:
            position: Position du moteur (MotorPosition.UPPER_LEFT, etc.)
            direction: Direction (MotorDirection.FORWARD ou BACK)
            speed: Vitesse en pourcentage (0-100)
        """
        # Convertir le pourcentage en valeur 0-255
        speed_value = int((speed / 100) * 255)
        speed_value = max(0, min(255, speed_value))  # Limiter entre 0 et 255

        # Récupérer les registres du moteur
        reg_a, reg_b = self.MOTOR_REGISTERS[position]

        # Définir la direction
        if direction == MotorDirection.FORWARD:
            if position in [MotorPosition.UPPER_RIGHT, MotorPosition.LOWER_RIGHT]:
                # Moteurs droits (M1 et M3)
                self._i2c_write(reg_a, speed_value)
                self._i2c_write(reg_b, 0)
            else:
                # Moteurs gauches (M2 et M4)
                self._i2c_write(reg_a, 0)
                self._i2c_write(reg_b, speed_value)
        else:  # BACK
            if position in [MotorPosition.UPPER_RIGHT, MotorPosition.LOWER_RIGHT]:
                # Moteurs droits (M1 et M3)
                self._i2c_write(reg_a, 0)
                self._i2c_write(reg_b, speed_value)
            else:
                # Moteurs gauches (M2 et M4)
                self._i2c_write(reg_a, speed_value)
                self._i2c_write(reg_b, 0)

    def stop(self):
        """Arrête tous les moteurs"""
        for reg_a, reg_b in self.MOTOR_REGISTERS.values():
            self._i2c_write(reg_a, 0)
            self._i2c_write(reg_b, 0)

    def move_forward(self, speed):
        """
        Avance tout droit

        Args:
            speed: Vitesse en pourcentage (0-100)
        """
        self.motor(MotorPosition.UPPER_LEFT, MotorDirection.FORWARD, speed)
        self.motor(MotorPosition.LOWER_LEFT, MotorDirection.FORWARD, speed)
        self.motor(MotorPosition.UPPER_RIGHT, MotorDirection.FORWARD, speed)
        self.motor(MotorPosition.LOWER_RIGHT, MotorDirection.FORWARD, speed)

    def move_backward(self, speed):
        """
        Recule tout droit

        Args:
            speed: Vitesse en pourcentage (0-100)
        """
        self.motor(MotorPosition.UPPER_LEFT, MotorDirection.BACK, speed)
        self.motor(MotorPosition.LOWER_LEFT, MotorDirection.BACK, speed)
        self.motor(MotorPosition.UPPER_RIGHT, MotorDirection.BACK, speed)
        self.motor(MotorPosition.LOWER_RIGHT, MotorDirection.BACK, speed)

    def turn_left(self, speed):
        """
        Tourne à gauche (rotation sur place)

        Args:
            speed: Vitesse en pourcentage (0-100)
        """
        self.motor(MotorPosition.UPPER_LEFT, MotorDirection.BACK, speed)
        self.motor(MotorPosition.LOWER_LEFT, MotorDirection.BACK, speed)
        self.motor(MotorPosition.UPPER_RIGHT, MotorDirection.FORWARD, speed)
        self.motor(MotorPosition.LOWER_RIGHT, MotorDirection.FORWARD, speed)

    def turn_right(self, speed):
        """
        Tourne à droite (rotation sur place)

        Args:
            speed: Vitesse en pourcentage (0-100)
        """
        self.motor(MotorPosition.UPPER_LEFT, MotorDirection.FORWARD, speed)
        self.motor(MotorPosition.LOWER_LEFT, MotorDirection.FORWARD, speed)
        self.motor(MotorPosition.UPPER_RIGHT, MotorDirection.BACK, speed)
        self.motor(MotorPosition.LOWER_RIGHT, MotorDirection.BACK, speed)

    def set_led(self, led, state):
        """
        Contrôle les LEDs colorées

        Args:
            led: LED à contrôler (LedCount.LEFT ou RIGHT)
            state: État de la LED (LedState.ON ou OFF)
        """
        self._i2c_write(led, state)

    def set_servo_angle(self, angle):
        """
        Définit l'angle du servo moteur

        Args:
            angle: Angle en degrés (-90 à 90)

        Le servo garde sa position jusqu'au prochain appel ou à cleanup().
        """
        # Servo standard : 1 ms (-90°) à 2 ms (+90°), une impulsion toutes les 20 ms
        self.servo.angle(angle)

    def read_line_sensor(self, sensor):
        """
        Lit un capteur de suivi de ligne

        Args:
            sensor: Capteur à lire (LineTrackingSensor.LEFT, CENTER, ou RIGHT)

        Returns:
            0 si ligne noire détectée, 1 sinon
        """
        return self.line_sensors[sensor].value()

    def read_ultrasonic(self):
        """
        Lit la distance du capteur ultrason

        Returns:
            Distance en centimètres (0 si erreur)
        """
        # Envoyer une impulsion trigger
        self.trig.value(0)
        sleep_us(2)
        self.trig.value(1)
        sleep_us(10)
        self.trig.value(0)

        # Mesurer le temps de l'écho (timeout 35ms = ~6m)
        timeout = 35000
        start = ticks_us()

        # Attendre que l'écho passe à HIGH
        while self.echo.value() == 0:
            if ticks_diff(ticks_us(), start) > timeout:
                # Utiliser la dernière valeur valide si disponible
                if self.last_ultrasonic_time != 0:
                    return round(self.last_ultrasonic_time / 58)
                return 0

        pulse_start = ticks_us()

        # Attendre que l'écho passe à LOW
        while self.echo.value() == 1:
            if ticks_diff(ticks_us(), pulse_start) > timeout:
                if self.last_ultrasonic_time != 0:
                    return round(self.last_ultrasonic_time / 58)
                return 0

        pulse_end = ticks_us()
        pulse_duration = ticks_diff(pulse_end, pulse_start)

        # Sauvegarder pour la prochaine fois
        if pulse_duration > 0:
            self.last_ultrasonic_time = pulse_duration

        # Calculer la distance en cm (vitesse du son: 343 m/s)
        # distance = (temps * vitesse du son) / 2
        # temps en microsecondes, donc distance en cm = temps / 58
        distance = round(pulse_duration / 58)

        return distance

    def cleanup(self):
        """Nettoie les ressources (arrête les moteurs et le servo)"""
        self.stop()
        self.servo.detach()
