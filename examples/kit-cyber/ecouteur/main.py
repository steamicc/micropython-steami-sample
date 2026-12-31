"""Kit cybersécurité : carte sonde de l'écouteur radio.

Programme d'observation passive pour l'écouteur radio du wiki du LAB. La carte
passe la radio en écoute brute de tous les groupes (trames du kit commençant
par le marqueur 0x03) et n'émet jamais rien.

Sortie série (115200 bauds) :
- au démarrage : `ECOUTEUR READY <nom_radio>`, ou `ECOUTEUR OLD_FIRMWARE` si le
  firmware ne dispose pas encore de `Radio.sniff`, ou `ECOUTEUR NO_RADIO` si la
  pile radio n'a pas démarré ;
- ensuite, une ligne par trame distincte reçue : `F <HEX> <RSSI>`, avec
  dédoublonnage sur place des répétitions (fenêtre de 10 s).

Écran : titre « Écouteur », nom radio de la carte et compteur des messages
entendus. Le contenu des messages n'est jamais affiché sur la carte.

Matériel : une carte STeaMi branchée en USB (V1b ou V1c).

Firmware STeaMi MicroPython v0.72.0 ou plus récent (`Radio.sniff`).

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Radio, Screen

DEDOUBLONNAGE_MS = 10000
MAX_CACHE = 32


def _hex(octets):
    return ''.join('{:02X}'.format(b) for b in octets)


def _afficher(ecran, nom, compteur):
    unite = 'message' if compteur <= 1 else 'messages'
    ecran.clear()
    ecran.title('Écouteur')
    ecran.subtitle(nom, '{} {}'.format(compteur, unite))
    ecran.show()


def _purger(cache, maintenant):
    while cache and ticks_diff(maintenant, cache[0][1]) > DEDOUBLONNAGE_MS:
        cache.pop(0)


def _vu(cache, cle, maintenant):
    _purger(cache, maintenant)
    for k, _ in cache:
        if k == cle:
            return True
    if len(cache) >= MAX_CACHE:
        cache.pop(0)
    cache.append((cle, maintenant))
    return False


def main():
    # L'écran d'abord : la radio prend de la mémoire.
    ecran = Screen()
    ecran.begin()
    radio = Radio()

    if not hasattr(radio, 'sniff'):
        print('ECOUTEUR OLD_FIRMWARE')
        ecran.clear()
        ecran.title('Écouteur')
        ecran.subtitle('Firmware ancien', 'Maj requise')
        ecran.show()
        return

    if not radio.begin():
        print('ECOUTEUR NO_RADIO')
        ecran.clear()
        ecran.title('Écouteur')
        ecran.subtitle('Radio absente')
        ecran.show()
        return

    nom = radio.name()
    radio.sniff(True)
    print('ECOUTEUR READY ' + nom)

    compteur = 0
    trames_vues = []
    messages_vus = []
    _afficher(ecran, nom, compteur)

    while True:
        recu = radio.receive_frame()
        if recu is not None:
            donnees, rssi = recu
            maintenant = ticks_ms()
            if not _vu(trames_vues, donnees, maintenant):
                print('F {} {}'.format(_hex(donnees), rssi))
            cle_msg = donnees[2:5]
            if not _vu(messages_vus, cle_msg, maintenant):
                compteur += 1
                _afficher(ecran, nom, compteur)
        else:
            sleep_ms(10)


main()
