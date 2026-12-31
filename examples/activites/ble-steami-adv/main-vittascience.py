"""Activité « Réseau de cartes qui partagent leur distance en BLE », version en blocs Vittascience.

Même réseau que `main.py` : chaque carte mesure une distance avec son capteur VL53L1X,
l'annonce en BLE sous le nom STeaMi- suivi des 2 derniers octets de son adresse, écoute les
autres cartes STeaMi et affiche sa distance et celles de 4 cartes entendues. La console série
(`mpremote`) affiche chaque distance reçue, en mm.

C'est le programme en blocs de la page Activités du wiki, écrit comme les blocs le régénèrent
avec les blocs Bluetooth (`steami.Radio`) ; `main.py` est la version complète (aioble et
asyncio). La trame est la même (nom complet 0x09, puis la distance en mm sur 2 octets, int16
petit-boutiste, sans identifiant de fabricant) : une carte avec ce programme et une carte avec
`main.py`, ou avec le croquis Arduino, se voient. Il diffère de `main.py` :
  - la radio alterne d'elle-même annonce (toutes les 150 ms) et écoute, de 0,2 à 0,7 s par
    cycle, au lieu du cycle 200 ms d'écoute, 250 ms de pause, 200 ms d'annonce, 200 ms de
    pause ; la console n'écrit plus les étapes de ce cycle (« Tâche BLE : ... ») ;
  - une seule boucle, toutes les 200 ms, lit le capteur, met à jour l'annonce, écrit les
    distances reçues depuis le tour précédent (une ligne par carte, même si plusieurs trames
    sont arrivées) et redessine l'écran (au lieu de trois tâches asyncio, le capteur lu
    chaque seconde) ;
  - l'écran montre les 4 cartes au signal le plus fort (au lieu des 4 entendues le plus
    récemment), et une carte muette depuis 3 s en disparaît.

Matériel : capteur de distance VL53L1X, radio BLE et écran de la carte. Il faut au moins
2 cartes pour voir un échange.

Si la radio ne démarre pas, mettre à jour la pile sans fil de la carte
(https://wiki.steami.cc/docs/software/preparer/pile-radio).

Firmware STeaMi MicroPython v0.64.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Distance, Radio, Screen
from time import sleep_ms

ecran = Screen()
ecran.begin()
capteur = Distance()
radio = Radio()


def centrer_x(gabarit):
    return (ecran.width - len(gabarit) * 8) // 2


nom_carte = radio.name()
print('Nom de la carte : ' + nom_carte)
radio.set_interval(150)
radio.listen()
while True:
    distance_locale = capteur.read()
    radio.advertise(nom_carte, distance_locale)
    cartes = radio.devices('STeaMi')
    for nom in cartes:
        if radio.received(nom) and radio.value(nom) is not None:
            print('Reçu de ' + nom + ' : ' + str(radio.value(nom)) + ' mm')
    lignes = []
    for nom in cartes:
        mm = radio.value(nom)
        if len(lignes) < 4 and mm is not None:
            lignes.append(nom[-4:] + ': ' + str(mm))
    hauteur_ligne = ecran.text_height() + ecran.u(2)
    ecran.clear()
    ecran.text(str(nom_carte), at='N')
    ecran.text('Moi : ' + str(distance_locale), at=(centrer_x('Moi : XXX'), ecran.u(34)))
    y = ecran.u(50)
    for ligne in lignes:
        ecran.text(str(ligne), at=(centrer_x('XXXX: XXX'), y))
        y = hauteur_ligne + y
    ecran.show()
    sleep_ms(200)
