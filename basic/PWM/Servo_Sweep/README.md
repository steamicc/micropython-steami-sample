# Test de Servo Moteur - Balayage (Sweep)

Balaie un servomoteur de -90° à +90° par pas de 10°, revient à -90°, puis le ramène au centre (0°). Croquis Arduino jumeau : [`activites/pwm-servo-sweep`](https://github.com/steamicc/arduino-steami-sample/tree/main/examples/activites/pwm-servo-sweep).

## Câblage

- **Signal** : P0 (modifier `SERVO_PIN` dans `main.py` pour une autre broche)
- **Alimentation** : 5 V externe ; le connecteur de la carte ne fournit que du 3,3 V, trop peu pour la plupart des servomoteurs
- **Masse** : le GND du servo et celui de l'alimentation reliés au GND de la carte

## Fonctionnement

Un servo standard attend une impulsion toutes les 20 ms (50 Hz) : 1 ms pour -90°, 1,5 ms pour 0° et 2 ms pour +90°.

P0 (PC4) n'a pas de canal de timer, et le Timer 1 sert au buzzer. Le module `servo.py` produit donc les impulsions par interruptions du Timer 2 : l'interruption de début de période lève la broche, une interruption de comparaison la rabaisse après la largeur voulue. Il marche sur n'importe quelle broche, comme la bibliothèque `Servo` d'Arduino, et règle l'impulsion à la microseconde.

## Exécution

Depuis ce dossier, `servo.py` à côté de `main.py` :

```bash
mpremote mount . run main.py
```

## Sortie attendue

```
============================================================
Test de Servo Moteur - Balayage (Sweep)
============================================================

Configuration:
  Pin: P0
  Angle:  -90° (duty: 5.0%)
✓ Servo sur P0 à 50Hz

Test de balayage du servo:
Le servo va bouger de -90° à +90° puis retour
Observez le mouvement du servo

Balayage vers la droite (-90° -> +90°)...
  Angle:  -90° (duty: 5.0%)
  Angle:  -80° (duty: 5.3%)
  ...
  Angle:   90° (duty: 10.0%)

Balayage vers la gauche (+90° -> -90°)...
  ...

Retour au centre (0°)...

✓ Test réussi!
  La pin P0 fonctionne avec le servo logiciel (Timer 2)
```

## Dépannage

Si le servo ne bouge pas ou tremble : vérifier l'alimentation 5 V (un servo tire des pointes de courant), la masse commune et le câblage du signal.
