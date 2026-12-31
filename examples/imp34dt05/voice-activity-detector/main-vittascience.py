"""Microphone : détecter une voix, version en blocs.

Écrit comme les blocs le régénèrent. La LED verte s'allume quand le niveau sonore dépasse de 10 dB
le bruit de fond, et ce fond se met à jour tout seul. Avec le niveau seul : un autre bruit prolongé
allume aussi la LED, contrairement à `main.py`.

Matériel : le microphone et la LED de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Led
from steami import Microphone
import utime

steami_led = Led()
steami_microphone = Microphone()

print('Garder le silence...')
utime.sleep(1)
fond = steami_microphone.read()
serie = 0
parle = False
debut = 0
derniere = 0
while True:
    niveau = steami_microphone.read()
    maintenant = utime.ticks_ms()
    if niveau > fond + 10:
        serie = serie + 1
        fond = fond + 0.001 * (niveau - fond)
    else:
        serie = 0
        fond = fond + 0.05 * (niveau - fond)
    if serie >= 2:
        derniere = maintenant
        if not parle:
            parle = True
            debut = maintenant
            steami_led.on(Led.GREEN)
            print('Voix')
    if parle and utime.ticks_diff(maintenant, derniere) > 400:
        parle = False
        steami_led.off(Led.GREEN)
        print('Silence après ' + str(utime.ticks_diff(derniere, debut)) + ' ms')
    utime.sleep_ms(50)
