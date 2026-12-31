"""Kit cybersécurité, chapitre 13 : carte client, messages chiffrés.

D'après le livret Kit cybersécurité de Vittascience, chapitre 13, CC BY-NC-SA.

Deuxième étape du chapitre 13 : les messages chiffrés. La carte échange d'abord les clés avec le
serveur (requête `CLE`, comme à l'étape 1). Le bouton A envoie `MDP_SET` pour faire sauvegarder le
mot de passe `saucisse` par le serveur, le bouton B envoie `MDP_GET` pour le récupérer. Le nom de
la requête et son contenu sont chiffrés tous les deux avec la clé publique du serveur ; les réponses
arrivent chiffrées avec la clé publique du client, que sa clé privée déchiffre : `MDP_SET` fait
défiler `MDP SAUVEGARDE`, `MDP_GET` fait défiler le mot de passe. Un message qui ne se déchiffre
pas est ignoré.

Les boutons ne font rien tant que la clé du serveur n'est pas arrivée (le livret planterait ici).

La clé reçue est relue avec le bloc « convertir le texte en clé » (`key_from_text`), qui lit
le texte lui-même et refuse tout ce qui n'est pas une clé : le livret utilise `exec` ici, la
faille des chapitres 10 à 12, que ce portage évite.

Le RSA est celui des blocs, à 8 bits : chaque nombre premier fait 8 bits, donc chaque caractère
chiffré tient dans 6 octets au plus et chaque message reste sous 128 octets (mot de passe de 10
caractères au plus).

L'écran affiche le titre « Client » et le nom radio de la carte, avec les icônes d'activité
radio en haut.

Un envoi bloque la carte environ 0,8 s pour un message de 22 octets au plus, puis 0,6 s par tranche
de 22 octets en plus (mesuré sur V1c), et jusqu'à 3 s de plus si d'autres cartes émettent : le
programme teste « a été appuyé » (le bouton appuyé depuis le dernier test), pas « est appuyé ».

Matériel : deux cartes STeaMi (client et serveur).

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
