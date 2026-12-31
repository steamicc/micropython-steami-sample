"""Kit cybersécurité, chapitre 14 : carte client, version en blocs Vittascience.

D'après le livret Kit cybersécurité de Vittascience, chapitre 14, CC BY-NC-SA.

Client du chapitre 14, devant un serveur qui envoie un certificat. Au démarrage, la carte envoie sa
clé publique dans la requête `CCERTIFICAT`. Le premier certificat `SCERTIFICAT` reçu est gardé et
n'est plus remplacé : la carte en tire le nom du serveur et sa clé publique, sans vérifier qui l'a
envoyé (c'est la faille du chapitre). Le bouton A envoie `CMDP_SET` (le mot de passe `saucisse`),
le bouton B envoie `CMDP_GET`, chiffrés avec la clé du certificat. Les réponses `SMDP_SET` et
`SMDP_GET` sont déchiffrées avec la clé privée du client. Le certificat reçu s'écrit dans la
console. Les requêtes portent un préfixe : `C` pour le client, `S` pour le serveur.

Le certificat est un texte plat, `SRV;n e` : l'identité `SRV`, un point-virgule, puis la clé
publique (les deux nombres `n` et `e` séparés par une espace). Il se lit avec « découper le
texte » (séparateur `;`) et « convertir le texte en clé », sans `exec`. Le livret écrit le
certificat comme une liste Python relue avec `exec`.

Les boutons ne font rien tant que la clé du serveur n'est pas arrivée (le livret planterait ici).

Le RSA est celui des blocs, à 8 bits : chaque nombre premier fait 8 bits, donc chaque caractère
chiffré tient dans 6 octets au plus et chaque message reste sous 128 octets (mot de passe de 10
caractères au plus).

L'écran affiche le titre « Client » et le nom radio de la carte, avec les icônes d'activité
radio en haut.

Un envoi bloque la carte environ 0,8 s pour un message de 22 octets au plus, puis 0,6 s par tranche
de 22 octets en plus (mesuré sur V1c), et jusqu'à 3 s de plus si d'autres cartes émettent : le
programme teste « a été appuyé » (le bouton appuyé depuis le dernier test), pas « est appuyé ».

Matériel : trois cartes STeaMi (client, serveur et malveillante).

Firmware STeaMi MicroPython v0.70.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Radio
import random
import math
from steami import Screen
from steami import Buttons
from steami import key_from_text
import utime

steami_screen = Screen()
steami_screen.begin()
steami_radio = Radio()
steami_buttons = Buttons()

def math_gcd(a, b):
    while b:
        new_b = a % b
        a = b
        b = new_b
    return abs(a)

def math_gcde(a, b):
    r = a
    rp = b
    u = 1
    up = 0
    v = 0
    vp = 1
    while rp != 0:
        q = divmod(r, rp)[0]
        new_rp = r - q * rp
        r = rp
        rp = new_rp
        new_up = u - q * up
        u = up
        up = new_up
        new_vp = v - q * vp
        v = vp
        vp = new_vp
    return [r, u, v]

def math_isPrime(n):
    if not isinstance(n, int or float):
        try:
            n = float(n)
        except:
            return False
    if n == 2 or n == 3:
        return True
    if n <= 1 or n % 1 != 0:
        return False
    if n % 2 == 0 or n % 3 == 0:
        return False
    for x in range(6, int(math.sqrt(n)) + 2, 6):
        if n % (x - 1) == 0 or n % (x + 1) == 0:
            return False
    return True

def math_generate_prime(bits):
    if bits < 8 or bits > 32:
        raise ValueError('bits must be between 8 and 32')
    low = 1 << bits - 1
    high = (1 << bits) - 1
    while True:
        n = random.randint(low, high)
        if n % 2 == 0:
            n += 1
        if math_isPrime(n):
            return n

def math_RSA_generate_keys(bits):
    if bits < 8 or bits > 32:
        raise ValueError('bits must be between 8 and 32')
    p = math_generate_prime(bits)
    q = math_generate_prime(bits)
    while p == q:
        q = math_generate_prime(bits)
    n = p * q
    phi = (p - 1) * (q - 1)
    e = 65537
    if math_gcd(e, phi) != 1:
        e = random.randint(3, phi - 1)
        while math_gcd(e, phi) != 1:
            e = random.randint(3, phi - 1)
    r, u, v = math_gcde(e, phi)
    d = u % phi
    pub = (n, e)
    priv = (n, d)
    return [pub, priv]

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

def math_RSA_decipher_message(cipher_text, key):
    n, exp = key
    cipher_numbers = cipher_text.strip().split()
    message_chars = []
    for c_str in cipher_numbers:
        c = int(c_str)
        m = math_mod_pow(c, exp, n)
        message_chars.append(chr(m))
    return ''.join(message_chars)

steami_radio_asked.append(2)

steami_radio.set_group(0)
cles = math_RSA_generate_keys(8)
cle_publique = cles[0]
cle_privee = cles[1]
certificat_serveur = ''
nom_serveur = ''
cle_serveur = 0
mdp = 'saucisse'
steami_screen.clear()
steami_screen.title('Client')
steami_screen.subtitle(*str(steami_radio.name()).split('\n'))
steami_screen.show()
steami_radio.show_activity(steami_screen)
steami_radio.send_value('CCERTIFICAT', str(cle_publique))

while True:
    if steami_buttons.was_pressed('A'):
        if cle_serveur != 0:
            steami_radio.send_value(math_RSA_cipher_message('CMDP_SET', cle_serveur), math_RSA_cipher_message(mdp, cle_serveur))
    if steami_buttons.was_pressed('B'):
        if cle_serveur != 0:
            steami_radio.send_value(math_RSA_cipher_message('CMDP_GET', cle_serveur), math_RSA_cipher_message('a', cle_serveur))
    name, value = steami_radio_take(2)
    if name != None:
        if name == 'SCERTIFICAT':
            if certificat_serveur == '':
                morceaux = str(value).split(';')
                try:
                    cle_serveur = key_from_text(morceaux[1])
                    nom_serveur = morceaux[0]
                    certificat_serveur = str(value)
                    print('certificat recu : ' + str(certificat_serveur))
                except:
                    pass
        else:
            try:
                name_dechiffre = math_RSA_decipher_message(name, cle_privee)
                if name_dechiffre == 'SMDP_SET':
                    steami_screen.scroll('MDP SAUVEGARDE')
                elif name_dechiffre == 'SMDP_GET':
                    steami_screen.scroll(math_RSA_decipher_message(value, cle_privee))
            except:
                pass
    utime.sleep_ms(50)
