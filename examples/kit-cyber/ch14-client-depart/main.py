"""Kit cybersécurité, chapitre 14 : carte client, programme de départ.

D'après le livret Kit cybersécurité de Vittascience, chapitre 14, CC BY-NC-SA.

Programme de départ du client du chapitre 14 : le client du chapitre 13, avec ses requêtes `CLE`
et `MDP_SET` et `MDP_GET`. Il reste à passer aux certificats : envoyer `CCERTIFICAT` au lieu de
`CLE`, attendre `SCERTIFICAT`, garder le premier certificat reçu (`SRV;n e`, à découper avec
« découper le texte » puis à convertir avec « convertir le texte en clé »), et préfixer les
requêtes par `C` (client) et `S` (serveur). Correction : `../ch14-client`.

L'écran affiche le titre « Client » et le nom radio de la carte, avec les icônes d'activité
radio en haut.

Matériel : trois cartes STeaMi (client, serveur et malveillante).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

import random
from time import sleep_ms

from steami import Buttons, Radio, Screen, key_from_text

GROUPE = 0
MOT_DE_PASSE = 'saucisse'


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
boutons = Buttons()
radio = Radio()
radio.set_group(GROUPE)

ecran.clear()
ecran.title('Client')
ecran.subtitle(*radio.name().split('\n'))
ecran.show()
radio.show_activity(ecran)

cle_publique, cle_privee = generer_cles()
cle_serveur = None
radio.send_value('CLE', str(cle_publique))

while True:
    if boutons.was_pressed('A') and cle_serveur is not None:
        radio.send_value(chiffrer('MDP_SET', cle_serveur), chiffrer(MOT_DE_PASSE, cle_serveur))
    if boutons.was_pressed('B') and cle_serveur is not None:
        radio.send_value(chiffrer('MDP_GET', cle_serveur), chiffrer('a', cle_serveur))
    recu = radio.receive()
    if recu is not None:
        _genre, nom, valeur, _expediteur = recu
        if nom == 'CLE':
            cle_serveur = key_from_text(str(valeur))
        elif nom:
            try:
                nom_clair = dechiffrer(nom, cle_privee)
                if nom_clair == 'MDP_SET':
                    ecran.scroll('MDP SAUVEGARDE')
                elif nom_clair == 'MDP_GET':
                    ecran.scroll(dechiffrer(str(valeur), cle_privee))
            except Exception:
                pass
    sleep_ms(50)
