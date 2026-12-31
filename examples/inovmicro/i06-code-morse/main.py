"""Fiche I-Novmicro : envoyer des messages en code Morse.

D'après la fiche Envoyer des messages en code Morse du wiki du LAB (I-Novmicro #2), adaptée de Let's STEAM, CC BY-SA 4.0.

Un émetteur Morse : chaque appui sur le bouton A joue un point (un La, 440 Hz, pendant 100 ms),
chaque appui sur B un trait (300 ms). La console série (`mpremote`) écrit « . » ou « - » à
chaque signal. Pour envoyer SOS : A A A, pause, B B B, pause, A A A. Le son est coupé quand le
programme s'arrête (Ctrl-C dans la console).

Matériel : le buzzer et les boutons A et B de la carte, sur toutes les révisions. Aucun montage.

`tone(frequence, duree_ms)` lance la note et rend la main : la note s'arrête seule, d'où le
`sleep_ms()` qui attend la fin de sa durée. Un appui pendant un signal est retenu et joué après.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, no_tone, tone

FREQUENCE = 440  # un La, en hertz
DUREE_POINT = 100  # en millisecondes (codage Morse standard)
DUREE_TIRET = 300

boutons = Buttons()
boutons.begin()


def beep(duree_ms):
    """Joue un La pendant la durée demandée."""
    tone(FREQUENCE, duree_ms)
    sleep_ms(duree_ms)


print('Émetteur Morse prêt. A = point, B = tiret. Ctrl+C pour arrêter.')

try:
    while True:
        if boutons.was_pressed('A'):
            print('.', end='')
            beep(DUREE_POINT)
        if boutons.was_pressed('B'):
            print('-', end='')
            beep(DUREE_TIRET)
        sleep_ms(20)
finally:
    no_tone()
