"""Jauge de batterie : l'alarme de batterie faible.

La LED rouge clignote quand la batterie descend à 20 % ou moins, et le buzzer sonne deux fois
quand elle tombe à 5 % ou moins. La charge s'écrit sur la console série (`mpremote`) à chaque
vérification, une fois par seconde :
  Charge : 18 % - faible
  Charge : 4 % - CRITIQUE
Ctrl-C arrête le programme, coupe le buzzer et éteint la LED.

Matériel : la jauge BQ27441, sur le bus I2C interne de toutes les révisions, la LED rouge et le
buzzer de la carte. La jauge ne répond qu'avec une batterie branchée. Aucun montage. Si la jauge
ne répond pas, le programme l'écrit et s'arrête.

Les seuils se règlent selon l'usage : la LED prévient tôt, le buzzer seulement quand la carte est
sur le point de s'éteindre.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from bq27441 import BQ27441
from steami import Led, Steami, no_tone, tone

# À régler selon l'usage : la LED prévient tôt, le buzzer seulement quand la carte est sur le
# point de s'éteindre.
SEUIL_FAIBLE_POURCENT = 20
SEUIL_CRITIQUE_POURCENT = 5

FREQUENCE_BIP_HZ = 1500
DUREE_BIP_MS = 200
PERIODE_MS = 1000


def clignoter():
    led.on(Led.RED)
    sleep_ms(500)
    led.off(Led.RED)


def bipper_deux_fois():
    for _ in range(2):
        # tone() ne bloque pas : attendre le bip et une courte pause.
        tone(FREQUENCE_BIP_HZ, DUREE_BIP_MS)
        sleep_ms(DUREE_BIP_MS + 100)


led = Led()
led.off()

try:
    jauge = BQ27441(Steami.i2c())  # le bus interne de la carte
except OSError:
    jauge = None

if jauge is None:
    print('BQ27441 absent : vérifier le câblage.')
    raise SystemExit

try:
    while True:
        try:
            charge = jauge.state_of_charge()
        except OSError:
            # La jauge ne répond plus quand la batterie est retirée : réessayer à la
            # vérification suivante.
            print('Lecture du BQ27441 impossible.')
            sleep_ms(PERIODE_MS)
            continue

        if charge <= SEUIL_CRITIQUE_POURCENT:
            print('Charge : {} % - CRITIQUE'.format(charge))
            clignoter()
            bipper_deux_fois()
        elif charge <= SEUIL_FAIBLE_POURCENT:
            print('Charge : {} % - faible'.format(charge))
            clignoter()
        else:
            print('Charge : {} %'.format(charge))

        sleep_ms(PERIODE_MS)

except KeyboardInterrupt:
    pass
finally:
    no_tone()
    led.off()
