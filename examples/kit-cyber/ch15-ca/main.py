"""Kit cybersécurité, chapitre 15 : carte autorité de certification.

D'après le livret Kit cybersécurité de Vittascience, chapitre 15, CC BY-NC-SA.

Autorité de certification (CA, « Trent ») du chapitre 15. Sa paire de clés RSA est écrite en dur
dans le programme (la clé publique l'est aussi dans le client) et le mot de passe `saucisse` est
partagé avec le serveur honnête. À chaque requête `CVALIDER` (`SRV;n e;mot de passe`), la CA compare
le mot de passe : s'il est bon, elle répond `SVALIDER` avec le certificat signé
`SRV;n e;signature`, où la signature est l'identité `SRV` chiffrée avec la clé privée de la CA (des
nombres séparés par des espaces) ; sinon (mot de passe faux ou demande mal formée) elle répond
`validation echouee`. Seule la CA sait produire
une signature qui se déchiffre avec sa clé publique.

Le RSA est celui des blocs, à 8 bits : chaque nombre premier fait 8 bits, donc chaque caractère
chiffré tient dans 6 octets au plus et chaque message reste sous 128 octets (mot de passe de 10
caractères au plus).

Le programme d'une carte malveillante qui prendrait la place de la CA est celui du chapitre 14 :
`../ch14-malveillante`.

L'écran affiche le titre « CA » et le nom radio de la carte, avec les icônes d'activité
radio en haut.

Matériel : trois cartes STeaMi (CA, serveur et client ; la CA devient ensuite la malveillante).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms

from steami import Radio, Screen

GROUPE = 0
MOT_DE_PASSE = 'saucisse'
# La paire de clés de la CA est écrite en dur : la clé publique aussi, dans le client.
CLE_PUBLIQUE = (50429, 65537)
CLE_PRIVEE = (50429, 46793)


def puissance_modulo(base, exposant, modulo):
    """`base` puissance `exposant`, modulo `modulo`, sans calculer la puissance entière."""
    resultat = 1
    base %= modulo
    while exposant > 0:
        if exposant & 1:
            resultat = resultat * base % modulo
        exposant >>= 1
        base = base * base % modulo
    return resultat


def chiffrer(texte, cle):
    """Chiffre chaque caractère avec la clé `(n, exposant)` : des nombres séparés par une espace."""
    n, exposant = cle
    return ' '.join(str(puissance_modulo(ord(c), exposant, n)) for c in texte)


# L'écran d'abord : la radio prend de la mémoire.
ecran = Screen()
ecran.begin()
radio = Radio()
radio.set_group(GROUPE)

ecran.clear()
ecran.title('CA')
ecran.subtitle(*radio.name().split('\n'))
ecran.show()
radio.show_activity(ecran)

while True:
    recu = radio.receive()
    if recu is not None:
        _genre, nom, valeur, _expediteur = recu
        if nom == 'CVALIDER':
            morceaux = str(valeur).split(';')
            if len(morceaux) == 3 and morceaux[2] == MOT_DE_PASSE:
                identite, cle, _ = morceaux
                radio.send_value(
                    'SVALIDER', identite + ';' + cle + ';' + chiffrer(identite, CLE_PRIVEE)
                )
                ecran.scroll('certificat signe : ' + identite)
            else:
                radio.send_value('SVALIDER', 'validation echouee')
                ecran.scroll('validation echouee')
    sleep_ms(50)
