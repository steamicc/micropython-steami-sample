"""Télémètre : l'alarme de proximité.

Le buzzer sonne tant qu'un objet est à moins de 200 mm du capteur, et sa note monte quand
l'objet s'approche : 500 Hz à 200 mm, 1000 Hz à 100 mm, près de 1500 Hz tout contre. Sans objet à portée, il reste
muet. Une mesure de 0 veut dire que le capteur ne voit rien, pas un objet à 0 mm. La console
série (`mpremote`) écrit chaque mesure :
  Distance : 87 mm
Ctrl-C arrête le programme, et le buzzer est alors coupé.

Matériel : le télémètre VL53L1X, monté sur le bus I2C interne de toutes les révisions, et le
buzzer de la carte. Aucun montage. Si le capteur ne répond pas, le programme l'écrit et s'arrête.

`Distance` lit le capteur de la couche steami ; `tone()` et `no_tone()` pilotent le buzzer.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Distance, no_tone, tone

SEUIL_MM = 200

distance = Distance()
if not distance.begin():
    print('VL53L1X absent :', distance.error())  # un SystemExit n'afficherait rien
    raise SystemExit

try:
    while True:
        mesure = distance.read()
        print('Distance : {} mm'.format(mesure))

        # Mesure négative : le capteur ne voit rien à portée, ce n'est pas un objet à 0 mm.
        if 0 < mesure < SEUIL_MM:
            # Fréquence de 1500 (tout près) à 500 (à 200 mm)
            frequence = 1500 - (mesure * 5)
            # Limites de sécurité
            frequence = max(500, min(1500, frequence))

            tone(frequence)
        else:
            no_tone()

        sleep_ms(50)

except KeyboardInterrupt:
    pass
finally:
    no_tone()
