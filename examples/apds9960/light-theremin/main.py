"""APDS-9960 : le thérémine de lumière.

Change la hauteur du buzzer selon la lumière ambiante, sur une gamme pentatonique (15 notes de
131 à 880 Hz) pour un son toujours juste. Le buzzer n'est mis à jour que quand la note change.
Couvrir complètement le capteur coupe le son. La console série (`mpremote`) réécrit sur une même
ligne la lumière, la note et la fréquence :
  Lumière : 312 | Note : 7 | Fréquence : 330 Hz
et écrit `Muet` quand le son est coupé. Boucle sans fin : Ctrl-C arrête le programme et coupe le
buzzer.

Matériel : le capteur APDS-9960 (I2C, `0x39`), présent sur V1a et V1b seulement, et le buzzer, aucun
montage. Sur une V1c, qui n'a pas de capteur de lumière, le programme s'arrête avec une erreur
`OSError` à la création du pilote. Les bornes `LUMIERE_MIN` et `LUMIERE_MAX` dépendent de l'éclairage
de la pièce : les ajuster au besoin.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from apds9960 import uAPDS9960 as APDS9960
from steami import Steami, no_tone, tone

# Calibration
# Ajuster LUMIERE_MAX selon l'éclairage de la pièce
LUMIERE_MIN = 45
LUMIERE_MAX = 570

# Fréquences (Hz) : gamme pentatonique, toujours juste
NOTES_PENTATONIQUES = [
    131, 147, 165, 196, 220,  # octave 3
    262, 294, 330, 392, 440,  # octave 4
    523, 587, 659, 784, 880   # octave 5
]  # fmt: skip
NB_NOTES = len(NOTES_PENTATONIQUES)

# Initialisation du matériel
apds = APDS9960(Steami.i2c())
apds.enable_light_sensor()

print('=======================')
print('  Thérémine de lumière ')
print('=======================')
print('Bouger la main au-dessus du capteur.')
print('Le couvrir complètement coupe le son.')
print('Ctrl-C pour arrêter.')

# MÉMOIRE : la dernière fréquence jouée
derniere_freq = 0

try:
    while True:
        lumiere = apds.ambient_light()

        if lumiere < LUMIERE_MIN:
            # Ne touche au matériel et à la console que si le son n'était pas déjà coupé
            if derniere_freq != 0:
                no_tone()
                print('Muet')
                derniere_freq = 0
        else:
            # Borne la lumière à la plage attendue pour rester dans le tableau
            lumiere_bornee = max(LUMIERE_MIN, min(lumiere, LUMIERE_MAX))

            # Évite la division par zéro si LUMIERE_MAX n'est pas plus grand que LUMIERE_MIN
            plage = LUMIERE_MAX - LUMIERE_MIN
            if plage <= 0:
                plage = 1

            # Place la plage de lumière sur un indice du tableau de notes (0 à 14)
            indice_note = (lumiere_bornee - LUMIERE_MIN) * (NB_NOTES - 1) // plage

            # Fréquence juste de cette note
            freq = NOTES_PENTATONIQUES[indice_note]

            # Met à jour le buzzer
            if freq != derniere_freq:
                tone(freq)
                print(
                    'Lumière : {} | Note : {} | Fréquence : {} Hz'.format(
                        lumiere, indice_note, freq
                    ),
                    end='\r',
                )
                derniere_freq = freq

        sleep_ms(20)

except KeyboardInterrupt:
    print('\nThérémine arrêté.')
finally:
    no_tone()
