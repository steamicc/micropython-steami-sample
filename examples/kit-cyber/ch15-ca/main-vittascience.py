"""Kit cybersécurité, chapitre 15 : carte autorité de certification, version en blocs Vittascience.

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

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Radio
from steami import Screen
import math
import utime

steami_screen = Screen()
steami_screen.begin()
steami_radio = Radio()

def steami_radio_take(want):
    if not steami_radio_pending:
        heard = steami_radio.receive()
        if heard != None:
            steami_radio_pending.append(heard)
            steami_radio_seen.clear()
    if not steami_radio_pending:
        return None if want < 2 else (None, None)
    message = steami_radio_pending[0]
    if message[0] == 0:
        kind = 0
    elif message[0] == 3 and message[1] == '':
        kind = 3
    elif message[1]:
        kind = 2
    else:
        kind = 1
    if kind == want:
        steami_radio_pending.pop(0)
        return message[2] if want < 2 else (message[1], message[2])
    if kind not in steami_radio_asked or len([w for w in steami_radio_seen if w == want]) >= len([k for k in steami_radio_asked if k == want]):
        steami_radio_pending.pop(0)
    else:
        steami_radio_seen.append(want)
    return None if want < 2 else (None, None)

steami_radio_pending = []
steami_radio_asked = []
steami_radio_seen = []

def math_mod_pow(base, exp, mod):
    base %= mod
    result = 1
    while exp > 0:
        if exp & 1:
            result = result * base % mod
        exp >>= 1
        base = base * base % mod
    return result

def math_RSA_cipher_message(message, key):
    n, exp = key
    cipher_numbers = []
    for ch in message:
        m = ord(ch)
        if m >= n:
            raise ValueError('Character code too large for key size.')
        c = math_mod_pow(m, exp, n)
        cipher_numbers.append(str(c))
    return ' '.join(cipher_numbers)

steami_radio_asked.append(2)

steami_radio.set_group(0)
cle_publique = [50429, 65537]
cle_privee = [50429, 46793]
mdp = 'saucisse'
steami_screen.clear()
steami_screen.title('CA')
steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
steami_screen.show()
steami_radio.show_activity(steami_screen)

while True:
    name, value = steami_radio_take(2)
    if name != None:
        if name == 'CVALIDER':
            morceaux = str(value).split(';')
            if len(morceaux) == 3 and morceaux[2] == mdp:
                steami_radio.send_value('SVALIDER', str(morceaux[0]) + ';' + str(morceaux[1]) + ';' + str(math_RSA_cipher_message(morceaux[0], cle_privee)))
                steami_screen.scroll('certificat signe : ' + str(morceaux[0]))
            else:
                steami_radio.send_value('SVALIDER', 'validation echouee')
                steami_screen.scroll('validation echouee')
    utime.sleep_ms(50)
