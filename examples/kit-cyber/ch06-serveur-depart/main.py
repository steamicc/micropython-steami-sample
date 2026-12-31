"""Kit cybersécurité, chapitre 6 : carte serveur, programme de départ.

D'après le livret Kit cybersécurité de Vittascience, chapitre 6, CC BY-NC-SA.

Programme de départ de la carte serveur : c'est le programme du chapitre 4, sans chiffrement, à
compléter avec le chiffre de César. Il reste à déchiffrer le nom et la valeur reçus, et à chiffrer
ceux de la réponse, avec le bloc de César (décalage de 3, le même que sur le client).
Correction : `../ch06-serveur`.

Carte serveur (la banque). À chaque requête `demande_solde`, le serveur cherche l'identifiant
reçu dans la liste `identifiants` et renvoie `reponse_solde` avec le solde de même position dans
la liste `soldes` ; si l'identifiant est inconnu, il renvoie -999 (le `try` évite que l'erreur
de la recherche arrête le programme). Les soldes sont écrits en lettres, car le chiffre de
César ne change que les lettres. L'écran affiche le titre « Serveur » et le nom radio de la carte, avec les icônes
d'activité radio en haut.

Matériel : trois cartes STeaMi (client, serveur et malveillante).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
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
