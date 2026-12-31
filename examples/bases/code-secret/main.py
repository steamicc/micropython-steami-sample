"""Bases de Python : les lettres sont des nombres.

Chiffre un message en décalant chaque lettre dans l'alphabet, comme le faisait Jules César, puis le
déchiffre. `ord()` donne le nombre d'une lettre (65 pour A), `chr()` la lettre d'un nombre.

`% 26` fait revenir à A après Z. Le même décalage, dans l'autre sens, rend le message d'origine.

Pour aller plus loin : changer la clé, ou retrouver un message en essayant les 25 clés. Ce code se
casse très vite : le kit cybersécurité en montre de plus solides.

Matériel : aucun, le message s'affiche dans la console. Toutes les révisions.

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

CLE = 3


def decaler(message, cle):
    resultat = ''
    for lettre in message:
        if 'A' <= lettre <= 'Z':
            rang = ord(lettre) - ord('A')
            lettre = chr((rang + cle) % 26 + ord('A'))
        resultat += lettre
    return resultat


message = 'BONJOUR STEAMI'
secret = decaler(message, CLE)
print('Message :', message)
print('Chiffré :', secret)
print('Déchiffré :', decaler(secret, -CLE))
