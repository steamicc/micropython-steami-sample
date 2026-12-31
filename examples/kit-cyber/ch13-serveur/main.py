"""Kit cybersécurité, chapitre 13 : carte serveur, messages chiffrés.

D'après le livret Kit cybersécurité de Vittascience, chapitre 13, CC BY-NC-SA.

Deuxième étape du chapitre 13 : les messages chiffrés. À la requête `CLE` du client, le serveur
relit la clé reçue et répond avec sa clé publique. Les autres messages sont déchiffrés avec la clé
privée du serveur : `MDP_SET` fait garder le mot de passe reçu (et répond `MDP_SET`), `MDP_GET`
renvoie le mot de passe gardé dans une requête `MDP_GET`. Les réponses sont chiffrées avec la
clé publique du client. La console montre le texte chiffré (une suite de nombres) puis le clair
après déchiffrement. Avant tout `MDP_SET`, `MDP_GET` ne renvoie rien. Un message qui ne se
déchiffre pas est ignoré.

La clé reçue est relue avec le bloc « convertir le texte en clé » (`key_from_text`), qui lit
le texte lui-même et refuse tout ce qui n'est pas une clé : le livret utilise `exec` ici, la
faille des chapitres 10 à 12, que ce portage évite.

Le RSA est celui des blocs, à 8 bits : chaque nombre premier fait 8 bits, donc chaque caractère
chiffré tient dans 6 octets au plus et chaque message reste sous 128 octets (mot de passe de 10
caractères au plus).

L'écran affiche le titre « Serveur » et le nom radio de la carte, avec les icônes d'activité
radio en haut.

Matériel : deux cartes STeaMi (client et serveur).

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
