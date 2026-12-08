"""Format des messages du scénario 3, commun aux périphériques et aux relais.

Module commun : la version de référence est dans `modules/`, chaque exemple en garde une
copie (voir `modules/README.md`).

Une annonce BLE classique tient en 31 octets au plus : un message est donc codé en binaire
plutôt qu'en JSON.

    Flags                       3 octets
    Nom complet                11 octets  ("STeaMi-P1")
    Données fabricant          10 octets  (longueur, type, identifiant, message)
                               --------
                               24 octets

Le message lui-même fait 6 octets, masqués par un XOR avec KEY :

    src   uint8  rang de l'émetteur d'origine dans NODES
    dst   uint8  rang du destinataire dans NODES
    seq   uint8  numéro de séquence de l'émetteur, de 0 à 255 puis recommence
    hop   uint8  nombre de relais traversés
    value int16  la distance en mm, petit-boutiste

La trame est octet pour octet celle des croquis Arduino (mesh.h) : des cartes MicroPython
et Arduino peuvent se mélanger dans un même maillage.
"""

import struct

NODES = (
    'STeaMi-P1',
    'STeaMi-P2',
    'STeaMi-P3',
    'STeaMi-R1',
    'STeaMi-R2',
    'STeaMi-R3',
)

KEY = 0x5A  # Clé XOR commune : masque les données, mais ce n'est pas un vrai chiffrement
COMPANY_ID = 0xFFFF  # Réservé par le Bluetooth SIG aux essais et aux prototypes
MAX_HOPS = 3  # Un relais abandonne un message déjà passé par 3 relais

_MESSAGE = '<BBBBh'


def xor_encrypt(data):
    """Applique un XOR avec KEY à chaque octet. Deux appels redonnent les données."""
    return bytes(b ^ KEY for b in data)


def encode(name, src, dst, seq, hop, value):
    """Renvoie la trame d'annonce d'un message annoncé par le nœud name.

    src est le nœud qui a créé le message : un relais le réannonce sous son propre nom,
    mais garde src, pour que les autres reconnaissent un doublon.
    """
    message = struct.pack(_MESSAGE, NODES.index(src), NODES.index(dst), seq & 0xFF, hop, value)
    man_data = struct.pack('<H', COMPANY_ID) + xor_encrypt(message)
    name = name.encode()
    payload = bytearray()
    payload += bytes((2, 0x01, 0x06))  # Flags : LE General Discoverable
    payload += bytes((len(name) + 1, 0x09)) + name
    payload += bytes((len(man_data) + 1, 0xFF)) + man_data
    return payload


def decode(adv_data):
    """Renvoie (src, dst, seq, hop, value) d'une trame d'annonce, ou None."""
    if not adv_data:  # aioble donne None pour un résultat sans données d'annonce
        return None
    i = 0
    while i + 1 < len(adv_data):
        length = adv_data[i]
        if length == 0:
            break
        if adv_data[i + 1] == 0xFF:
            man_data = bytes(adv_data[i + 2 : i + 1 + length])
            if len(man_data) != 8 or struct.unpack('<H', man_data[:2])[0] != COMPANY_ID:
                return None
            src, dst, seq, hop, value = struct.unpack(_MESSAGE, xor_encrypt(man_data[2:]))
            if src >= len(NODES) or dst >= len(NODES):
                return None
            return NODES[src], NODES[dst], seq, hop, value
        i += 1 + length
    return None


def is_new(last_seq, src, seq):
    """Vrai quand seq est plus récent que le dernier vu de src (et l'enregistre).

    Les numéros de séquence bouclent à 256 : un numéro jusqu'à 127 pas plus loin est plus récent.
    """
    last = last_seq.get(src)
    if last is not None and not 0 < (seq - last) % 256 < 128:
        return False
    last_seq[src] = seq
    return True
