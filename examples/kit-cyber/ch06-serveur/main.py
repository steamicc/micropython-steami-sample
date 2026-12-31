"""Kit cybersécurité, chapitre 6 : carte serveur.

D'après le livret Kit cybersécurité de Vittascience, chapitre 6, CC BY-NC-SA.

Carte serveur avec chiffrement de César. Même programme qu'au chapitre 4, mais le nom et la valeur
de chaque message sont déchiffrés à la réception et chiffrés à l'envoi avec le bloc de César
(décalage de 3, le même que sur le client). Si l'identifiant est inconnu, le serveur répond
`erreur` (chiffré). L'écran affiche le titre « Serveur » et le nom radio de la carte, avec les
icônes d'activité radio en haut.

Matériel : trois cartes STeaMi (client, serveur et malveillante).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Radio, Screen

GROUPE = 0
DECALAGE = 3
IDENTIFIANTS = ['abcdef', 'ghijkl', 'mnopqr', 'stuvwx']
SOLDES = ['cent vingt cinq', 'quarante six', 'mille trois cents quarante quatre', 'trois']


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
        if nom and cesar(nom, -DECALAGE) == 'demande_solde':
            try:
                index_solde = IDENTIFIANTS.index(cesar(str(valeur), -DECALAGE))
                radio.send_value(
                    cesar('reponse_solde', DECALAGE), cesar(SOLDES[index_solde], DECALAGE)
                )
            except ValueError:
                radio.send_value(cesar('reponse_solde', DECALAGE), cesar('erreur', DECALAGE))
    sleep_ms(50)
