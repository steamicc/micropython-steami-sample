"""Kit cybersécurité, chapitre 4 : carte serveur, programme de départ.

D'après le livret Kit cybersécurité de Vittascience, chapitre 4, CC BY-NC-SA.

Programme de départ de la carte serveur : le livret donne ici le programme complet, qui ne
diffère de la correction que par la taille des messages de la micro:bit (64 au lieu de 128),
réglage qui n'existe pas sur la STeaMi (messages de 128 octets au plus). Il est donc
identique à la correction. Rôle : voir `../ch04-serveur`.

Carte serveur (la banque). À chaque requête `demande_solde`, le serveur cherche l'identifiant
reçu dans la liste `identifiants` et renvoie `reponse_solde` avec le solde de même position dans
la liste `soldes` ; si l'identifiant est inconnu, il renvoie -999 (le `try` évite que l'erreur
de la recherche arrête le programme). Les soldes sont écrits en lettres, ce qui prépare le
chapitre 6. L'écran affiche le titre « Serveur » et le nom radio de la carte, avec les icônes
d'activité radio en haut.

Matériel : deux cartes STeaMi (client et serveur).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote mount . run main.py`.
"""

from time import sleep_ms

from steami import Radio, Screen

GROUPE = 0
IDENTIFIANTS = ['abcdef', 'ghijkl', 'mnopqr', 'stuvwx']
SOLDES = ['cent vingt cinq', 'quarante six', 'mille trois cents quarante quatre', 'trois']

# L'écran d'abord : la radio prend de la mémoire.
ecran = Screen()
ecran.begin()
radio = Radio()
radio.set_group(GROUPE)

ecran.clear()
ecran.title('Serveur')
ecran.subtitle(*radio.name().split('\n'))
ecran.show()
radio.show_activity(ecran)

while True:
    recu = radio.receive()
    if recu is not None:
        _genre, nom, valeur, _expediteur = recu
        if nom == 'demande_solde':
            try:
                index_solde = IDENTIFIANTS.index(valeur)
                radio.send_value('reponse_solde', SOLDES[index_solde])
            except ValueError:
                radio.send_value('reponse_solde', -999)
    sleep_ms(50)
