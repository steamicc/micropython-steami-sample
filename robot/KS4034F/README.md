# Bibliothèque MicroPython pour Keyestudio KS4034F

Bibliothèque MicroPython pour le robot Keyestudio KS4034F, écrite en s'inspirant de la bibliothèque MakeCode de Keyestudio, citée en référence.

## Installation

Copiez les fichiers `ks4034f.py` et `servo.py` sur la carte STeaMi (ou montez ce dossier avec `mpremote mount .`).

## Utilisation de base

```python
from ks4034f import KS4034F, MotorDirection, MotorPosition

# Initialiser le robot
robot = KS4034F()

# Avancer à 50% de vitesse
robot.move_forward(50)

# Reculer
robot.move_backward(50)

# Tourner à gauche
robot.turn_left(50)

# Tourner à droite
robot.turn_right(50)

# Arrêter
robot.stop()
```

## Caractéristiques

### Contrôle des moteurs

#### Moteurs individuels
```python
from ks4034f import MotorPosition, MotorDirection

# Contrôler un moteur spécifique
robot.motor(MotorPosition.UPPER_LEFT, MotorDirection.FORWARD, 50)
robot.motor(MotorPosition.LOWER_RIGHT, MotorDirection.BACK, 75)
```

Positions disponibles:
- `MotorPosition.UPPER_LEFT` - Moteur avant-gauche (M2)
- `MotorPosition.LOWER_LEFT` - Moteur arrière-gauche (M4)
- `MotorPosition.UPPER_RIGHT` - Moteur avant-droit (M1)
- `MotorPosition.LOWER_RIGHT` - Moteur arrière-droit (M3)

#### Mouvements de base
```python
# Tous les mouvements acceptent une vitesse de 0 à 100%
robot.move_forward(50)    # Avancer
robot.move_backward(50)   # Reculer
robot.turn_left(50)       # Tourner à gauche sur place
robot.turn_right(50)      # Tourner à droite sur place
robot.stop()              # Arrêter tous les moteurs
```

### LEDs colorées

```python
from ks4034f import LedCount, LedState

# Allumer/éteindre les LEDs
robot.set_led(LedCount.LEFT, LedState.ON)
robot.set_led(LedCount.RIGHT, LedState.OFF)
```

### Servo moteur

```python
# Définir l'angle du servo (-90 à 90 degrés)
robot.set_servo_angle(0)    # Centre
robot.set_servo_angle(90)   # Droite
robot.set_servo_angle(-90)  # Gauche
```

Le servo de la tourelle est sur P0. P0 (PC4) n'a pas de canal de timer : le module `servo.py` produit les impulsions par interruptions du Timer 2 (une impulsion de 1 à 2 ms toutes les 20 ms), comme la bibliothèque `Servo` d'Arduino. Le Timer 1 reste au buzzer.

### Capteur ultrason

```python
# Mesurer la distance en centimètres
distance = robot.read_ultrasonic()
print(f"Distance: {distance} cm")
```

### Capteurs de suivi de ligne

```python
from ks4034f import LineTrackingSensor

# Lire les capteurs (0 = ligne noire, 1 = blanc)
left = robot.read_line_sensor(LineTrackingSensor.LEFT)
center = robot.read_line_sensor(LineTrackingSensor.CENTER)
right = robot.read_line_sensor(LineTrackingSensor.RIGHT)
```

## Exemples

### Évitement d'obstacles

```python
from ks4034f import KS4034F
from time import sleep

robot = KS4034F()

while True:
    distance = robot.read_ultrasonic()

    if distance < 20 and distance > 0:
        # Obstacle détecté
        robot.move_backward(40)
        sleep(0.5)
        robot.turn_right(50)
        sleep(0.8)
    else:
        # Voie libre
        robot.move_forward(40)

    sleep(0.1)
```

### Suivi de ligne

```python
from ks4034f import KS4034F, LineTrackingSensor
from time import sleep

robot = KS4034F()

while True:
    left = robot.read_line_sensor(LineTrackingSensor.LEFT)
    center = robot.read_line_sensor(LineTrackingSensor.CENTER)
    right = robot.read_line_sensor(LineTrackingSensor.RIGHT)

    if center == 0:
        # Ligne au centre
        robot.move_forward(30)
    elif left == 0:
        # Ligne à gauche
        robot.turn_left(25)
    elif right == 0:
        # Ligne à droite
        robot.turn_right(25)
    else:
        # Pas de ligne
        robot.stop()

    sleep(0.1)
```

### Scanner ultrason

```python
from ks4034f import KS4034F
from time import sleep

robot = KS4034F()

# Scanner de -90° à 90°
for angle in range(-90, 91, 10):
    robot.set_servo_angle(angle)
    sleep(0.2)
    distance = robot.read_ultrasonic()
    print(f"Angle {angle}°: {distance} cm")

# Retour au centre
robot.set_servo_angle(0)
```

## Configuration personnalisée

Si votre câblage est différent, vous pouvez personnaliser les pins :

```python
robot = KS4034F(
    i2c_bus="I2CEXT",       # Bus I2C externe (I2C3)
    servo_pin="P0",         # Pin du servo
    trig_pin="P15",         # Pin trigger ultrason
    echo_pin="P16",         # Pin echo ultrason
    line_left_pin="P3",     # Pin capteur gauche
    line_center_pin="P4",   # Pin capteur centre
    line_right_pin="P10"    # Pin capteur droit
)
```

## Architecture technique

### Communication I2C

Le robot utilise un contrôleur STC15 à l'adresse I2C `0x30` pour contrôler les moteurs et LEDs.

#### Registres des moteurs

| Moteur | Position | Registre A | Registre B |
|--------|----------|------------|------------|
| M1 | Avant-droit | 0x01 | 0x02 |
| M2 | Avant-gauche | 0x03 | 0x04 |
| M3 | Arrière-droit | 0x05 | 0x06 |
| M4 | Arrière-gauche | 0x07 | 0x08 |

#### Registres des LEDs

| LED | Registre |
|-----|----------|
| Gauche | 0x09 |
| Droite | 0x0A |

### Pins par défaut

| Fonction | Pin |
|----------|-----|
| Servo | P0 |
| Ultrason Trigger | P15 |
| Ultrason Echo | P16 |
| Ligne Gauche | P3 |
| Ligne Centre | P4 |
| Ligne Droite | P10 |

## Nettoyage

Toujours appeler `cleanup()` à la fin pour arrêter les moteurs et libérer les ressources :

```python
try:
    robot.move_forward(50)
    # ... votre code ...
finally:
    robot.cleanup()
```

## Fichiers d'exemples

- [example_complete.py](example_complete.py) - Exemples complets de toutes les fonctionnalités
- [control_motors/main.py](control_motors/main.py) - Test simple des moteurs

## Différences avec la version MakeCode

1. **Syntaxe Python** : Utilisation de méthodes au lieu de fonctions globales
2. **Énumérations** : Utilisation de classes pour les constantes au lieu d'enums TypeScript
3. **Gestion des ressources** : Méthode `cleanup()` pour libérer les ressources
4. **Flexibilité** : Configuration des pins personnalisable à l'initialisation

## Licence

GPL-3.0-or-later, comme le reste du dépôt. La bibliothèque MakeCode de Keyestudio a servi de référence : ce code s'en inspire, ce n'en est pas un portage.
