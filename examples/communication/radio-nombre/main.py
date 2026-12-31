"""Communication : envoyer et recevoir un nombre par radio (dé radio).

Le même programme se téléverse sur deux cartes STeaMi ou plus : un appui sur le bouton A tire
un nombre entier au hasard entre 1 et 6 et l'envoie aux cartes du groupe 2. À la réception,
chaque carte affiche le nombre reçu sur l'écran et dans la console.

Pour envoyer un nombre seul (comme le bloc `[Radio] envoyer le nombre`), `send_value` prend un
nom vide (`''`).

Matériel : deux cartes STeaMi ou plus, équipées de la pile radio BLE HCI Layer. Même programme
sur toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

import random
from time import sleep_ms

from steami import Buttons, Radio, Screen

GROUPE = 2


def effacer_sous_icones():
    """Efface l'écran sauf la bande du haut (un dixième de la hauteur), où la radio dessine.

    ecran.clear() effacerait aussi l'icône de réception.
    """
    bande = ecran.height // 10
    ecran.rect(0, bande, ecran.width, ecran.height - bande, color=(0, 0, 0), fill=True)


# L'écran d'abord : la radio réserve de la mémoire vive sur le tas.
ecran = Screen()
ecran.begin()
boutons = Buttons()
radio = Radio()
radio.set_group(GROUPE)

ecran.clear()
ecran.title('Dé radio')
ecran.subtitle(radio.name())
ecran.show()
radio.show_activity(ecran)

while True:
    if boutons.was_pressed('A'):
        de = random.randint(1, 6)
        print('Envoi :', de)
        radio.send_value('', de)
    recu = radio.receive()
    if recu is not None:
        genre, nom, valeur, expediteur = recu
        # Nombre seul : genre 1 (entier) ou 2 (flottant), avec nom vide.
        if genre in (1, 2) and nom == '':
            print(expediteur, ':', valeur)
            effacer_sous_icones()
            ecran.title('Dé radio')
            ecran.value(valeur)
            ecran.subtitle('De ' + expediteur)
            ecran.show()
    sleep_ms(50)
