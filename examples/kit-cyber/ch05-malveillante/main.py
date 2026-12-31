"""Kit cybersécurité, chapitre 5 : carte malveillante.

D'après le livret Kit cybersécurité de Vittascience, chapitre 5, CC BY-NC-SA.

Carte malveillante : elle écoute sans rien envoyer. Tous les messages entendus s'écrivent dans la
console (nom et valeur), même chiffrés. La carte retient l'identifiant de la dernière
`demande_solde` ; quand la `reponse_solde` arrive, elle compose « identifiant : solde », l'écrit
dans la console et le fait défiler sur l'écran. L'écran affiche le titre « Malveillante » et le
nom radio de la carte, avec les icônes d'activité radio en haut.

Elle se joue avec le client et le serveur du chapitre 4, et reste la même au chapitre 6 : sa
console y montre alors des textes chiffrés et rien ne défile.

Matériel : trois cartes STeaMi (client, serveur et malveillante).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Radio, Screen

GROUPE = 0

# L'écran d'abord : la radio prend de la mémoire.
ecran = Screen()
ecran.begin()
radio = Radio()
radio.set_group(GROUPE)

solde = ''
identifiant = ''
ecran.clear()
ecran.title('Malveillante')
ecran.subtitle(*radio.name().split('\n'))
ecran.show()
radio.show_activity(ecran)

while True:
    recu = radio.receive()
    if recu is not None:
        _genre, nom, valeur, _expediteur = recu
        if nom:
            print(str(nom) + ' : ' + str(valeur))
        if nom == 'demande_solde':
            identifiant = valeur
        elif nom == 'reponse_solde':
            solde = valeur
            texte = str(identifiant) + ' : ' + str(solde)
            print(texte)
            ecran.scroll(texte)
    sleep_ms(50)
