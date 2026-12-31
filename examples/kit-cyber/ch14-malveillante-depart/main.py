"""Kit cybersécurité, chapitre 14 : carte malveillante, programme de départ.

D'après le livret Kit cybersécurité de Vittascience, chapitre 14, CC BY-NC-SA.

Programme de départ de la carte malveillante : le serveur du chapitre 14, sous le titre
« Malveillante ». Il reste à envoyer 10 fois le certificat `SCERTIFICAT` au démarrage, pour que le
client reçoive en premier celui de Mallory, et à faire défiler sur l'écran le mot de passe volé
dans `CMDP_SET`. Correction : `../ch14-malveillante`.

L'écran affiche le titre « Malveillante » et le nom radio de la carte, avec les icônes d'activité
radio en haut.

Matériel : trois cartes STeaMi (client, serveur et malveillante).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

import random
from time import sleep_ms

from steami import Radio, Screen, key_from_text

GROUPE = 0


def est_premier(n):
    """Vrai si `n` est premier (essai des diviseurs jusqu'à sa racine carrée)."""
    if n < 2:
        return False
    diviseur = 2
    while diviseur * diviseur <= n:
        if n % diviseur == 0:
            return False
        diviseur += 1
    return True


def nombre_premier():
    """Un nombre premier de 8 bits (de 128 à 255), tiré au hasard."""
    while True:
        n = random.randint(128, 255)
        if est_premier(n):
            return n


def inverse(a, modulo):
    """L'inverse de `a` modulo `modulo` (algorithme d'Euclide étendu)."""
    r0, r1 = a, modulo
    u0, u1 = 1, 0
    while r1 != 0:
        q = r0 // r1
        r0, r1 = r1, r0 - q * r1
        u0, u1 = u1, u0 - q * u1
    return u0 % modulo


def generer_cles():
    """Une paire de clés RSA : la clé publique `(n, e)` et la clé privée `(n, d)`."""
    p = nombre_premier()
    q = nombre_premier()
    while q == p:
        q = nombre_premier()
    e = 65537
    return (p * q, e), (p * q, inverse(e, (p - 1) * (q - 1)))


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


def dechiffrer(texte, cle):
    """Déchiffre des nombres séparés par des espaces avec la clé `(n, exposant)`."""
    n, exposant = cle
    return ''.join(chr(puissance_modulo(int(nombre), exposant, n)) for nombre in texte.split())


# L'écran d'abord : la radio prend de la mémoire.
ecran = Screen()
ecran.begin()
radio = Radio()
radio.set_group(GROUPE)

ecran.clear()
ecran.title('Malveillante')
ecran.subtitle(*radio.name().split('\n'))
ecran.show()
radio.show_activity(ecran)

cle_publique, cle_privee = generer_cles()
certificat = 'SRV;' + str(cle_publique[0]) + ' ' + str(cle_publique[1])
cle_client = None
mdp_client = None

while True:
    recu = radio.receive()
    if recu is not None:
        _genre, nom, valeur, _expediteur = recu
        if nom == 'CCERTIFICAT':
            cle_client = key_from_text(str(valeur))
            radio.send_value('SCERTIFICAT', certificat)
        elif nom:
            try:
                nom_clair = dechiffrer(nom, cle_privee)
                if nom_clair == 'CMDP_SET':
                    mdp_client = dechiffrer(str(valeur), cle_privee)
                    radio.send_value(chiffrer('SMDP_SET', cle_client), chiffrer('a', cle_client))
                elif nom_clair == 'CMDP_GET':
                    radio.send_value(
                        chiffrer('SMDP_GET', cle_client), chiffrer(mdp_client, cle_client)
                    )
            except Exception:
                pass
    sleep_ms(50)
