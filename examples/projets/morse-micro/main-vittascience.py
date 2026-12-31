"""Petit projet : écouter du Morse, version en blocs.

Écrit comme les blocs le régénèrent. Un son court est un point, un son long un trait ; après une
seconde de silence, la carte écrit la lettre et le texte. Au départ, rester silencieux une seconde :
la carte mesure le bruit de la pièce. Un son est fini dès qu'il
baisse de 10 dB sous le plus fort de la lettre : l'écho ne compte pas. Deux listes, les lettres et
leurs codes, remplacent la table de `main.py`.

Matériel : le microphone, l'écran et la LED de la carte, sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Led
from steami import Microphone
from steami import Screen
import utime

steami_screen = Screen()
steami_screen.begin()
steami_microphone = Microphone()
steami_led = Led()


def mesurer():
    while not steami_microphone.level_ready():
        utime.sleep_ms(1)
    return steami_microphone.read()


def message(ligne):
    steami_screen.clear()
    steami_screen.title('Morse')
    steami_screen.text(str(ligne), at='CENTER')
    steami_screen.show()


def decoder(signe):
    for i in range(0, len(codes), 1):
        if codes[int(i)] == signe:
            return lettres[int(i)]
    return '?'


lettres = [
    'A',
    'B',
    'C',
    'D',
    'E',
    'F',
    'G',
    'H',
    'I',
    'J',
    'K',
    'L',
    'M',
    'N',
    'O',
    'P',
    'Q',
    'R',
    'S',
    'T',
    'U',
    'V',
    'W',
    'X',
    'Y',
    'Z',
]
codes = [
    '.-',
    '-...',
    '-.-.',
    '-..',
    '.',
    '..-.',
    '--.',
    '....',
    '..',
    '.---',
    '-.-',
    '.-..',
    '--',
    '-.',
    '---',
    '.--.',
    '--.-',
    '.-.',
    '...',
    '-',
    '..-',
    '...-',
    '.--',
    '-..-',
    '-.--',
    '--..',
]
signe = ''
texte = ''
crete = 0
son = 0
silence = 0
steami_microphone.set_window(20)
message('Silence...')
seuil = 0
for count in range(50):
    niveau = mesurer()
    if niveau > seuil:
        seuil = niveau
seuil = seuil + 10
message('Ecoute')
while True:
    niveau = mesurer()
    if niveau > seuil and niveau > crete - 10:
        if niveau > crete:
            crete = niveau
        steami_led.on(Led.GREEN)
        son = son + 20
        silence = 0
    else:
        steami_led.off()
        if son >= 200:
            signe = signe + '-'
        elif son >= 40:
            signe = signe + '.'
        son = 0
        silence = silence + 20
        if silence == 1000:
            crete = 0
        if silence == 1000 and signe != '':
            texte = texte + decoder(signe)
            print('Texte : ' + str(texte))
            steami_screen.clear()
            steami_screen.title(str(signe))
            steami_screen.value(decoder(signe), unit='')
            steami_screen.subtitle(texte)
            steami_screen.show()
            signe = ''
