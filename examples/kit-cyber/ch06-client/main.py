"""Kit cybersécurité, chapitre 6 : carte client.

D'après le livret Kit cybersécurité de Vittascience, chapitre 6, CC BY-NC-SA.

Carte client avec chiffrement de César. Même programme qu'au chapitre 4, mais le nom et la valeur
de chaque message sont chiffrés avec le bloc de César (décalage de 3) à l'envoi, et déchiffrés à
la réception : le client affiche toujours le bon solde, alors que la carte malveillante ne voit
que des textes chiffrés. Le serveur doit utiliser le même décalage. Le chiffre de César ne
change que les lettres : les soldes sont écrits en lettres, pas en chiffres. L'écran affiche le
titre « Client » et le nom radio de la carte, avec les icônes d'activité radio en haut.

Un envoi bloque la carte environ 0,8 s pour un message de 22 octets au plus, puis 0,6 s par tranche
de 22 octets en plus (mesuré sur V1c), et jusqu'à 3 s de plus si d'autres cartes émettent : le
programme teste « a été appuyé » (le bouton appuyé depuis le dernier test), pas « est appuyé ».

Matériel : trois cartes STeaMi (client, serveur et malveillante).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Buttons, Radio, Screen

GROUPE = 0
DECALAGE = 3
IDENTIFIANT = 'abcdef'


def cesar(texte, decalage):
    """Décale chaque lettre de `decalage` rangs (négatif pour déchiffrer) ; le reste ne change pas."""
    resultat = ''
    for c in texte:
        minuscule = c.lower()
        if 'a' <= minuscule <= 'z':
            base = ord('A') if c != minuscule else ord('a')
            resultat += chr((ord(c) - base + decalage) % 26 + base)
        else:
            resultat += c
    return resultat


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
        radio.send_value(cesar('demande_solde', DECALAGE), cesar(IDENTIFIANT, DECALAGE))
    recu = radio.receive()
    if recu is not None:
        _genre, nom, valeur, _expediteur = recu
        if nom and cesar(nom, -DECALAGE) == 'reponse_solde':
            ecran.scroll(cesar(str(valeur), -DECALAGE))
    sleep_ms(50)
