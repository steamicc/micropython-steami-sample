"""Activité « Scénario 2 : premier relais » (STeaMi-R1), version en blocs Vittascience.

Même relais que `main.py` : il écoute les cartes STeaMi et retient la dernière distance
reçue de STeaMi-S. Il la classe sur trois niveaux : code 0 sous 300 mm (LED rouge), 1 sous
600 mm (LED verte), 2 au-delà ou quand le capteur ne voit rien (-1, « loin », LED bleue), et
annonce ce code d'un octet sous son nom, toutes les 150 ms. L'écran montre 4 cartes
entendues et le courant de la batterie ; la console série (`mpremote`) écrit chaque distance
reçue et chaque distance relayée. Les autres cartes : scenario-2-peripheral-1 (capteur),
scenario-2-relay-2 (STeaMi-R2) et scenario-2-peripheral-2 (actionneur), avec `main.py` ou
leur version en blocs. Il faut 4 cartes pour essayer le scénario 2.

Attention : le code 0 veut dire « proche » dans ce scénario, et « loin » dans le scénario 1
(scenario-1-*). Ne pas faire tourner les deux scénarios à portée l'un de l'autre.

C'est le programme en blocs de la page Activités du wiki, écrit comme les blocs le régénèrent
avec les blocs Bluetooth (`steami.Radio`) ; `main.py` est la version complète (aioble et
asyncio). Les trames sont les mêmes (distance reçue sur 2 octets, code annoncé sur 1 octet) :
ce relais parle au capteur et au second relais de `main.py` comme à ceux des blocs. Il
diffère de `main.py` :
  - la radio alterne d'elle-même écoute et annonce, de 0,2 à 0,7 s par cycle, au lieu du
    cycle 500 ms d'écoute, 550 ms de pause, 500 ms d'annonce, 200 ms de pause ; la console
    n'écrit plus les étapes de ce cycle (« Tâche BLE : ... », « Annonce ... ») ;
  - une distance nouvelle de STeaMi-S met à jour le code annoncé et allume la LED 500 ms ;
    l'annonce continue avec le dernier code et ne s'arrête que quand STeaMi-S se tait depuis
    3 s (au lieu d'une annonce de 500 ms par distance reçue) ;
  - le capteur est reconnu à son nom exact STeaMi-S (au lieu d'un nom qui commence par
    STeaMi-S), et une carte entre sur l'écran et dans la console par son nom (pas STeaMi-R...)
    au lieu de la longueur de sa donnée (2 octets) ;
  - une distance s'écrit une fois par tour de boucle et par carte, même si plusieurs trames
    sont arrivées ;
  - l'écran montre les 4 cartes au signal le plus fort (au lieu des 4 entendues le plus
    récemment), et une carte muette depuis 3 s en disparaît ; le courant s'écrit arrondi
    au dixième (`round`).

Matériel : jauge de batterie BQ27441, LED, radio BLE et écran de la carte.

Firmware STeaMi MicroPython v0.64.0 ou plus récent.

Lancer depuis le dossier du programme : `mpremote soft-reset mount . repl`, puis
`exec(open('main-vittascience.py').read())` à l'invite. Ctrl-C arrête le programme, Ctrl-] quitte
mpremote.
"""

from steami import Battery, Led, Radio, Screen
from time import sleep_ms

ecran = Screen()
ecran.begin()
batterie = Battery()
leds = Led()
radio = Radio()


def centrer_x(gabarit):
    return max((ecran.width - len(gabarit) * 8) // 2, 0)


NOM_CARTE = 'STeaMi-R1'
SEUIL_PROCHE_MM = 300
SEUIL_MOYEN_MM = 600
print('Nom de la carte : ' + NOM_CARTE)
radio.set_interval(150)
radio.listen()
while True:
    nouvelle_distance = False
    distance_relayee = 0
    lignes = []
    for nom in radio.devices('STeaMi'):
        valeur = radio.value(nom)
        if nom[:8] != 'STeaMi-R' and valeur is not None:
            if radio.received(nom):
                print('Reçu de ' + nom + ' : ' + str(valeur) + ' mm')
                if nom == 'STeaMi-S':
                    nouvelle_distance = True
                    distance_relayee = valeur
            if len(lignes) < 4:
                lignes.append(nom[-4:] + ': ' + str(valeur))
    courant = batterie.current()
    pas = ecran.text_height() + ecran.u(2)
    ecran.clear()
    ecran.text(str(NOM_CARTE), at='N')
    y = ecran.u(40)
    for ligne in lignes:
        ecran.text(str(ligne), at=(centrer_x('XXXX: XXX'), y))
        y = pas + y
    ecran.text(
        'I: ' + str(round(courant, 1)) + ' mA', at=(centrer_x('I: XX.X mA'), y + ecran.u(5))
    )
    ecran.show()
    if nouvelle_distance:
        print(NOM_CARTE + ' annonce la distance : ' + str(distance_relayee) + ' mm')
        # -1 (rien à portée) tombe dans « loin »
        if distance_relayee >= 0 and distance_relayee < SEUIL_PROCHE_MM:
            radio.advertise(NOM_CARTE, 0, size=1)
            leds.on(Led.RED)
        elif distance_relayee >= 0 and distance_relayee < SEUIL_MOYEN_MM:
            radio.advertise(NOM_CARTE, 1, size=1)
            leds.on(Led.GREEN)
        else:
            radio.advertise(NOM_CARTE, 2, size=1)
            leds.on(Led.BLUE)
        sleep_ms(500)
        leds.off()
    elif radio.value('STeaMi-S') is None:
        radio.stop_advertising()
    sleep_ms(200)
