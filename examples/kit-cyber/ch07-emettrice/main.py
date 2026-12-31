"""Kit cybersécurité, chapitre 7 : carte émettrice.

D'après le livret Kit cybersécurité de Vittascience, chapitre 7, CC BY-NC-SA.

Carte émettrice : le bouton A envoie par radio le bon mot de passe (`password`), le bouton B envoie
un texte qui n'est pas le mot de passe (`NIMPORTE QUOI`). La carte coffre-fort ne s'ouvre qu'avec
le bon, reçu lettre pour lettre. L'écran affiche le titre « Émettrice » et le nom radio de la
carte, avec les icônes d'activité radio en haut.

Un envoi bloque la carte environ 0,8 s pour un message de 22 octets au plus, puis 0,6 s par tranche
de 22 octets en plus (mesuré sur V1c), et jusqu'à 3 s de plus si d'autres cartes émettent : le
programme teste « a été appuyé » (le bouton appuyé depuis le dernier test), pas « est appuyé ».

Matériel : deux cartes STeaMi (coffre-fort et émettrice).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Radio, Screen

GROUPE = 0
BON_MOT_DE_PASSE = 'password'
MAUVAIS_MOT_DE_PASSE = 'NIMPORTE QUOI'

# L'écran d'abord : la radio prend de la mémoire.
ecran = Screen()
ecran.begin()
boutons = Buttons()
radio = Radio()
radio.set_group(GROUPE)

ecran.clear()
ecran.title('Émettrice')
ecran.subtitle(*radio.name().split('\n'))
ecran.show()
radio.show_activity(ecran)

while True:
    if boutons.was_pressed('A'):
        radio.send(BON_MOT_DE_PASSE)
    if boutons.was_pressed('B'):
        radio.send(MAUVAIS_MOT_DE_PASSE)
    sleep_ms(50)
