"""IO : trois mélodies sur le buzzer.

Joue une mélodie joyeuse (bouton A), triste (bouton B) ou épique (bouton MENU). Une mélodie est une
liste de notes : la fréquence en hertz, puis la durée en millisecondes. Une fréquence de 0 est un
silence.

À essayer : composer sa propre mélodie, et la jouer avec un bouton de la croix.

Matériel : le buzzer et les boutons A, B et MENU de la carte, sur toutes les révisions. Aucun
montage.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, no_tone, tone

# fmt: off
JOYEUSE = [(523, 200), (659, 200), (784, 300), (659, 200), (784, 200), (880, 300), (0, 100), (784, 150), (880, 150), (988, 400), (0, 100), (880, 200), (784, 200), (659, 300)]
TRISTE = [(659, 400), (0, 100), (587, 300), (0, 100), (523, 500), (0, 100), (494, 400), (523, 600), (0, 200), (440, 300), (392, 600), (0, 200), (440, 300)]
EPIQUE = [(440, 100), (523, 100), (659, 200), (784, 200), (988, 300), (880, 100), (784, 100), (659, 200), (0, 100), (659, 100), (784, 100), (988, 300), (1047, 400), (988, 150), (880, 150), (784, 300)]
# fmt: on

boutons = Buttons()
boutons.begin()


def jouer(melodie):
    for frequence, duree in melodie:
        if frequence > 0:
            tone(frequence, duree)
        sleep_ms(duree)


print('A : joyeuse, B : triste, MENU : épique')
try:
    while True:
        bouton = boutons.wait_for_press()
        if bouton == 'A':
            print('Mélodie joyeuse')
            jouer(JOYEUSE)
        elif bouton == 'B':
            print('Mélodie triste')
            jouer(TRISTE)
        elif bouton == 'MENU':
            print('Mélodie épique')
            jouer(EPIQUE)
finally:
    no_tone()
