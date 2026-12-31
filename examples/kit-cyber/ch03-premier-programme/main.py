"""Kit cybersécurité, chapitre 3 : premier programme.

D'après le livret Kit cybersécurité de Vittascience, chapitre 3, CC BY-NC-SA.

Le même programme se téléverse sur toutes les cartes : le bouton A envoie la chaîne
« Bonjour ! » par radio aux autres cartes du groupe 0, et chaque chaîne reçue défile sur
l'écran. L'écran affiche le titre « Premier programme » et le nom radio de la carte, avec
les icônes d'activité radio en haut (envoi et réception). Le groupe 0 est celui de toutes les
corrections du kit : pour que plusieurs équipes ne s'entendent pas, changer `GROUPE` (0 à 255)
sur les cartes de chaque équipe.

Un envoi bloque la carte environ 0,8 s pour un message de 22 octets au plus, puis 0,6 s par tranche
de 22 octets en plus (mesuré sur V1c), et jusqu'à 3 s de plus si d'autres cartes émettent : le
programme teste « a été appuyé » (le bouton appuyé depuis le dernier test), pas « est appuyé ».

Matériel : une carte STeaMi (3 cartes pour voir l'échange).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Radio, Screen

GROUPE = 0
MESSAGE = 'Bonjour !'

# L'écran d'abord : la radio prend de la mémoire.
ecran = Screen()
ecran.begin()
boutons = Buttons()
radio = Radio()
radio.set_group(GROUPE)

ecran.clear()
ecran.title('Premier programme')
ecran.subtitle(*radio.name().split('\n'))
ecran.show()
radio.show_activity(ecran)

while True:
    if boutons.was_pressed('A'):
        radio.send(MESSAGE)
    recu = radio.receive()
    if recu is not None:
        genre, _nom, texte, _expediteur = recu
        # Genre 0 : une chaîne ; les valeurs (genres 1 à 3) ne concernent pas ce programme.
        if genre == 0:
            ecran.scroll(texte)
    sleep_ms(50)
