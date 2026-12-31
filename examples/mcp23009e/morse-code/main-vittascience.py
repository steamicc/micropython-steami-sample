"""D-PAD : écrire en Morse, version en blocs.

Écrit comme les blocs le régénèrent. Droite brève : un point. Droite longue : un trait. Gauche
valide la lettre, haut ajoute une espace, bas efface le signe. Le buzzer sonne pendant l'appui, et la
console n'écrit que le texte.

Matériel : la croix, l'écran et le buzzer de la carte. Aucun montage, toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Buttons
from steami import Screen
from steami import tone
import utime

steami_screen = Screen()
steami_screen.begin()
steami_buttons = Buttons()


def afficher():
    steami_screen.clear()
    steami_screen.title('Morse')
    steami_screen.value(signe, unit='')
    steami_screen.subtitle(texte)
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
afficher()
while True:
    if steami_buttons.is_pressed('RIGHT'):
        debut = utime.ticks_ms()
        while steami_buttons.is_pressed('RIGHT'):
            tone(int(700), int(50))
            utime.sleep_ms(20)
        if utime.ticks_diff(utime.ticks_ms(), debut) < 400:
            signe = signe + '.'
        else:
            signe = signe + '-'
        afficher()
    if steami_buttons.was_pressed('LEFT'):
        texte = texte + decoder(signe)
        signe = ''
        print('Texte : ' + str(texte))
        afficher()
    if steami_buttons.was_pressed('UP'):
        texte = texte + ' '
        afficher()
    if steami_buttons.was_pressed('DOWN'):
        signe = ''
        afficher()
    utime.sleep_ms(10)
