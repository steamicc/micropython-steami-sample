"""Petit projet : un instrument à air, version en blocs.

Écrit comme les blocs le régénèrent. La main, au-dessus du capteur de distance, choisit une note
parmi cinq, de 5 à 35 cm. Pencher la carte à gauche joue plus grave, à droite plus aigu. Main
retirée, silence.

Matériel : le capteur de distance, l'accéléromètre, le buzzer et l'écran de la carte. Aucun
montage, toutes les révisions.

Firmware STeaMi MicroPython v0.86.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Accelerometer
from steami import Distance
from steami import Screen
from steami import no_tone
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_distance = Distance()
steami_accelerometer = Accelerometer()


def dire(titre, texte):
    steami_screen.clear()
    steami_screen.title(str(titre))
    steami_screen.text(str(texte), at='CENTER')
    steami_screen.show()


noms = ['DO', 'RE', 'MI', 'SOL', 'LA']
notes = [262, 294, 330, 392, 440]
ancienne = 0
dire('Instrument', 'silence')
while True:
    mesure = steami_distance.read()
    pente = steami_accelerometer.y()
    frequence = 0
    if mesure >= 50 and mesure < 350:
        rang = int((mesure - 50) / 60)
        frequence = notes[int(rang)] * 2
        if pente < -0.35:
            frequence = notes[int(rang)]
        elif pente > 0.35:
            frequence = notes[int(rang)] * 4
    if frequence != ancienne:
        ancienne = frequence
        if frequence > 0:
            tone(int(frequence), int(0))
            dire(noms[int(rang)], str(frequence) + ' Hz')
        else:
            no_tone()
            dire('Instrument', 'silence')
    utime.sleep_ms(20)
