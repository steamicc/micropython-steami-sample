"""I-Novmicro i16 : station météo à plusieurs cartes, carte émettrice.

Une carte mesure la température, l'arrondit à l'unité et l'envoie par radio sous le nom `temp`, dans
le groupe 1. Elle attend ensuite entre 4 et 6 secondes, au hasard : deux émettrices ne parlent ainsi
pas toujours en même temps. L'écran montre la dernière mesure envoyée et le nom radio de la carte.

Les deux autres émettrices de la station ont le même programme, avec un autre capteur et un autre
nom : `Humidity` et `hum`, `Pressure` et `pres`. La carte collectrice a le programme
`i16-station-collectrice`.

Matériel : deux à quatre cartes STeaMi équipées de la pile radio BLE HCI Layer : une collectrice et
une à trois émettrices. Toutes les révisions de la carte.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from random import randint
from time import sleep_ms

from steami import Radio, Screen, Temperature

GROUPE = 1
NOM = 'temp'
PAUSE_MIN_MS = 4000
PAUSE_MAX_MS = 6000

# L'écran d'abord : la radio réserve de la mémoire vive sur le tas.
ecran = Screen()
ecran.begin()
capteur = Temperature()
capteur.begin()
radio = Radio()
radio.set_group(GROUPE)
radio.show_activity(ecran)

while True:
    mesure = round(capteur.read())
    ecran.clear()
    ecran.title('Émettrice')
    ecran.value(mesure, label=NOM)
    ecran.subtitle(radio.name())
    ecran.show()
    radio.send_value(NOM, mesure)
    print('Envoi', NOM, '=', mesure)
    sleep_ms(randint(PAUSE_MIN_MS, PAUSE_MAX_MS))
