"""Kit cybersécurité, chapitre 4 : carte client.

D'après le livret Kit cybersécurité de Vittascience, chapitre 4, CC BY-NC-SA.

Carte client (l'application bancaire). Un appui sur le bouton A envoie la requête
`demande_solde`, avec l'identifiant du client, aux cartes du groupe 0. Quand la réponse
`reponse_solde` du serveur arrive, le solde défile sur l'écran ; les autres messages sont
ignorés. L'écran affiche le titre « Client » et le nom radio de la carte, avec les icônes
d'activité radio en haut.

Un envoi bloque la carte environ 0,8 s pour un message de 22 octets au plus, puis 0,6 s par tranche
de 22 octets en plus (mesuré sur V1c), et jusqu'à 3 s de plus si d'autres cartes émettent : le
programme teste « a été appuyé » (le bouton appuyé depuis le dernier test), pas « est appuyé ».

Matériel : deux cartes STeaMi (client et serveur).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Radio, Screen

GROUPE = 0
IDENTIFIANT = 'abcdef'

# L'écran d'abord : la radio prend de la mémoire.
ecran = Screen()
ecran.begin()
boutons = Buttons()
radio = Radio()
radio.set_group(GROUPE)

ecran.clear()
ecran.title('Client')
ecran.subtitle(*radio.name().split('\n'))
ecran.show()
radio.show_activity(ecran)

while True:
    if boutons.was_pressed('A'):
        radio.send_value('demande_solde', IDENTIFIANT)
    recu = radio.receive()
    if recu is not None:
        _genre, nom, valeur, _expediteur = recu
        if nom == 'reponse_solde':
            ecran.scroll(str(valeur))
    sleep_ms(50)
