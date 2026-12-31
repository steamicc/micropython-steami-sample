"""Kit cybersécurité, chapitre 13 : carte client, échange de clés.

D'après le livret Kit cybersécurité de Vittascience, chapitre 13, CC BY-NC-SA.

Première étape du chapitre 13 : l'échange des clés publiques. Au démarrage, la carte génère sa
paire de clés RSA et envoie au serveur la requête `CLE` avec sa clé publique, écrite en texte.
Quand la requête `CLE` du serveur arrive, la carte relit la clé et la fait défiler sur l'écran.
Les messages sont des nombres : une carte qui écoute ne voit passer que des clés publiques.

La clé reçue est relue avec le bloc « convertir le texte en clé » (`key_from_text`), qui lit
le texte lui-même et refuse tout ce qui n'est pas une clé : le livret utilise `exec` ici, la
faille des chapitres 10 à 12, que ce portage évite.

Le RSA est celui des blocs, à 8 bits : chaque nombre premier fait 8 bits, donc chaque caractère
chiffré tient dans 6 octets au plus et chaque message reste sous 128 octets (mot de passe de 10
caractères au plus).

L'écran affiche le titre « Client » et le nom radio de la carte, avec les icônes d'activité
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


# L'écran d'abord : la radio prend de la mémoire.
ecran = Screen()
ecran.begin()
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
    recu = radio.receive()
    if recu is not None:
        _genre, nom, valeur, _expediteur = recu
        if nom == 'CLE':
            cle_serveur = key_from_text(str(valeur))
            ecran.scroll('cle serveur recue : ' + str(cle_serveur))
    sleep_ms(50)
