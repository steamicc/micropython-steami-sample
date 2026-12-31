"""Activité « Scénario 3 : périphérique P1 » (maillage de 3 périphériques et 3 relais).

Maillage BLE de 6 cartes, sans point central : 3 périphériques (STeaMi-P1, P2, P3) et
3 relais (STeaMi-R1, R2, R3). Chaque périphérique mesure une distance avec son capteur
VL53L1X et l'envoie au périphérique suivant de la chaîne (P1 -> P2 -> P3 -> P1). Les
relais retransmettent les messages de façon distribuée : un message arrive même quand son
destinataire est hors de portée de l'émetteur.

Les 6 cartes, un dossier chacun, à lancer chacune sur sa carte :
  scenario-3-peripheral-1  P1  réagit à P3, LED verte
  scenario-3-peripheral-2  P2  réagit à P1, LED rouge
  scenario-3-peripheral-3  P3  réagit à P2, LED bleue
  scenario-3-relay-1, scenario-3-relay-2, scenario-3-relay-3  R1, R2, R3  relais
Il faut 6 cartes pour le scénario complet (3 au minimum pour voir passer un message : un
périphérique émetteur, un relais, un périphérique destinataire). Chaque dossier contient
sa copie de mesh.py et de peripheral_base.py ou relay_base.py. Des cartes MicroPython et
Arduino (croquis scenario-3-*) peuvent se mélanger : les trames sont identiques.

Format des messages : une annonce BLE tient en 31 octets au plus, donc le message est
codé en binaire dans les données fabricant, derrière l'identifiant 0xFFFF (réservé aux
essais) :
  src    uint8  émetteur d'origine (rang dans NODES : 0 = P1 ... 5 = R3)
  dst    uint8  destinataire
  seq    uint8  numéro de séquence de l'émetteur, de 0 à 255 puis recommence
  hop    uint8  nombre de relais traversés
  value  int16  distance en mm
Ces 6 octets sont masqués par un XOR avec une clé commune : ce n'est pas un vrai
chiffrement, il suffit de connaître la clé, ou d'essayer les 256 valeurs. Avec le nom du
nœud et les Flags, l'annonce fait 24 octets. Le format est dans mesh.py. hop augmente à
chaque relais : au-delà de MAX_HOPS (3), le message n'est plus retransmis, ce qui évite
les boucles infinies.

Ce périphérique, STeaMi-P1 : il lit la distance, l'annonce 500 ms à destination de STeaMi-P2
avec un nouveau numéro de séquence, puis écoute les relais environ 1 s pour recevoir les messages
qui lui sont destinés. Il allume sa LED verte quand la distance reçue de STeaMi-P3 est sous
300 mm, et l'éteint sinon, y compris pour -1 (rien à portée, donc loin). L'écran montre
« Périphérique » et son nom ; la console série (`mpremote`) suit les envois et les
réceptions. Exemple :
  Périphérique STeaMi-P1 actif, envoie à STeaMi-P2
  STeaMi-P1 a envoyé 812 mm à STeaMi-P2 (séq. 43)
  STeaMi-P1 a reçu 250 mm de STeaMi-P3 via STeaMi-R1 (1 sauts)

Matériel : capteur de distance VL53L1X, LED, radio BLE et écran de la carte.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis `import main` à
l'invite. Ctrl-C arrête le programme, Ctrl-] quitte mpremote.

Firmware STeaMi MicroPython v0.63.3 ou plus récent.
"""

import asyncio

from steami import Distance, Led, Screen

ecran = Screen()
ecran.begin()  # en premier : l'image prend beaucoup de mémoire
distance = Distance()
leds = Led()

from peripheral_base import run  # noqa: E402  (après ecran.begin() : le tampon est alloué d'un bloc)

asyncio.run(run('STeaMi-P1', ecran, distance, leds, Led.GREEN))
