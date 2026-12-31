"""Kit cybersécurité, chapitre 14 : carte serveur, programme de départ.

D'après le livret Kit cybersécurité de Vittascience, chapitre 14, CC BY-NC-SA.

Programme de départ du serveur du chapitre 14 : le serveur du chapitre 13. Il reste à construire son
certificat `SRV;n e` et à l'envoyer dans `SCERTIFICAT` à chaque `CCERTIFICAT`, au lieu de
répondre `CLE`, avec les préfixes `C` (client) et `S` (serveur) sur les requêtes chiffrées.
Correction : `../ch14-serveur`.

L'écran affiche le titre « Serveur » et le nom radio de la carte, avec les icônes d'activité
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
ecran.title('Serveur')
ecran.subtitle(*radio.name().split('\n'))
ecran.show()
radio.show_activity(ecran)

cle_publique, cle_privee = generer_cles()
cle_client = None
mdp_client = None

while True:
    recu = radio.receive()
    if recu is not None:
        _genre, nom, valeur, _expediteur = recu
        if nom == 'CLE':
            cle_client = key_from_text(str(valeur))
            radio.send_value('CLE', str(cle_publique))
        elif nom:
            print('chiffre : ' + nom)
            try:
                nom_clair = dechiffrer(nom, cle_privee)
                print('clair : ' + nom_clair)
                if nom_clair == 'MDP_SET':
                    mdp_client = dechiffrer(str(valeur), cle_privee)
                    radio.send_value(chiffrer('MDP_SET', cle_client), chiffrer('a', cle_client))
                elif nom_clair == 'MDP_GET':
                    radio.send_value(
                        chiffrer('MDP_GET', cle_client), chiffrer(mdp_client, cle_client)
                    )
            except Exception:
                pass
    sleep_ms(50)
